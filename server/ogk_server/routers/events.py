"""/events: agent gửi dữ liệu sử dụng và heartbeat 60 giây.

Quy tắc cứng (Quy định 4): máy đã thu hồi hoặc đã gỡ thì KHÔNG nhận thêm bất cứ dữ liệu nào (403 từ `active_device`).
Chỉ lưu tên ứng dụng và tên miền, không lưu nội dung nào khác."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import Clock, to_iso
from ..context import AppContext
from ..deps import active_device, get_ctx, get_db
from ..models import Device, UsageEvent
from ..event_types import DOMAIN_TYPES, second_level
from ..schemas import MAX_APP_HASHES, ClockChangeIn, EventsIn, EventsOut, HeartbeatIn, HeartbeatOut, normalize_domain
from ..services import commands as command_service
from ..services import devices as device_service
from ..services import policy as policy_service

router = APIRouter(prefix="/events", tags=["events"])

#: Sự kiện có giờ ở tương lai quá ngần này phút là đồng hồ máy trẻ chạy sai: bỏ.
MAX_FUTURE = timedelta(minutes=5)


def _span(seconds: int) -> str:
    minutes = abs(seconds) // 60
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    parts = [f"{n} {unit}" for n, unit in ((days, "ngày"), (hours, "giờ"), (minutes, "phút")) if n]
    return " ".join(parts) or f"{abs(seconds)} giây"


def describe_clock_change(change: ClockChangeIn, clock: Clock) -> str:
    """Câu cho phụ huynh và trẻ đọc. Nói rõ là không có thêm giờ, và không đổ lỗi: Windows tự chỉnh giờ cũng có thể gây ra."""
    way = "tới" if change.shift_seconds > 0 else "lùi"
    moment = _parse(change.at)
    when = f" lúc {clock.local(moment):%H:%M %d/%m}" if moment else ""
    how = "" if change.source == "jump" else " (phát hiện khi đối chiếu giờ máy chủ)"
    return f"Giờ máy bị chỉnh {way} {_span(change.shift_seconds)}{when}{how}. Giờ Xanh vẫn tính theo giờ thật nên không có thêm thời gian."


def _parse(at: str) -> datetime | None:
    try:
        moment = datetime.fromisoformat(at.replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


@router.post("", response_model=EventsOut)
def ingest(
    body: EventsIn, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> EventsOut:
    """Nhận một lô sự kiện (lược đồ của đề F3.1; dạng cũ của agent được đổi sang dạng mới). Gửi lại cùng lô (mất mạng, thử lại)
    không bị đếm trùng nhờ client_event_id."""
    events = body.upgraded()
    now = ctx.clock.now()
    oldest = now - timedelta(days=ctx.settings.retention_days)
    existing = set(
        db.scalars(
            select(UsageEvent.client_event_id).where(
                UsageEvent.device_id == device.id, UsageEvent.client_event_id.in_([e.client_event_id for e in events])
            )
        )
    )
    policy = policy_service.ensure(db, device.child)
    known_apps = {a["id"] for a in policy.data["apps"]}
    new_apps: list[dict] = []

    accepted = duplicates = rejected = 0
    seen: set[str] = set()
    for event in events:
        if event.client_event_id in existing or event.client_event_id in seen:
            duplicates += 1
            continue
        moment = _parse(event.ts)
        if moment is None or moment < oldest or moment > now + MAX_FUTURE:
            rejected += 1
            continue
        subject = event.subject
        if event.type in DOMAIN_TYPES:
            # Đề F3.1: chỉ tên miền cấp hai, không bao giờ địa chỉ đầy đủ hay tên miền con.
            subject = second_level(normalize_domain(subject))
            if not subject:
                rejected += 1
                continue
        elif event.type in ("app_start", "app_stop") and subject not in known_apps and subject not in {a["id"] for a in new_apps}:
            new_apps.append(policy_service.new_app(subject))
        seen.add(event.client_event_id)
        db.add(
            UsageEvent(
                device_id=device.id,
                child_id=device.child_id,
                client_event_id=event.client_event_id,
                ts=moment.astimezone(timezone.utc).replace(tzinfo=None),
                local_date=ctx.clock.local_date(moment),
                type=event.type,
                subject=subject,
                duration_sec=event.duration_sec,
                policy_id=event.policy_id,
            )
        )
        accepted += 1

    if new_apps:
        # Ứng dụng lạ lần đầu xuất hiện: thêm vào chính sách như "Ứng dụng mới cài" để phụ huynh phân loại.
        data = dict(policy.data)
        data["apps"] = [*data["apps"], *new_apps]
        policy_service.replace_data(policy, data)
        if data["notifyNewApps"]:
            for app in new_apps:
                audit.record(db, ctx.clock, actor="system", child_id=device.child_id, action="Phát hiện ứng dụng mới", detail=app["name"])
    device.last_seen = ctx.clock.db_now()
    device.status = "online"
    return EventsOut(accepted=accepted, duplicates=duplicates, rejected=rejected)


@router.post("/heartbeat", response_model=HeartbeatOut)
def heartbeat(
    body: HeartbeatIn, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> HeartbeatOut:
    """Agent báo "còn sống" mỗi 60 giây, kèm các lần giờ máy bị đổi nếu có. Phản hồi mang theo giờ máy chủ (để agent
    đối chiếu đồng hồ), lệnh đang chờ, và cho biết chính sách có cũ không."""
    device.last_seen = ctx.clock.db_now()
    device.status = "online"
    for change in body.clock_changes:
        audit.record(db, ctx.clock, actor="system", child_id=device.child_id, action=audit.CLOCK_CHANGED, detail=describe_clock_change(change, ctx.clock))
    policy = policy_service.ensure(db, device.child)
    if body.app_hashes:
        data, added = policy_service.learn_app_hashes(policy.data, [(h.app, h.sha256) for h in body.app_hashes], MAX_APP_HASHES)
        if data != policy.data:
            policy_service.replace_data(policy, data)  # tăng số bản: agent tải lại và nhận ra tệp đổi tên ở lần sau
            if data["notifyNewApps"]:
                for app_id in added:
                    audit.record(db, ctx.clock, actor="system", child_id=device.child_id, action="Phát hiện ứng dụng mới", detail=app_id)
    return HeartbeatOut(
        server_time=to_iso(ctx.clock.db_now()) or "",
        latest_policy_version=policy.version,
        policy_stale=body.policy_version != policy.version,
        commands=[command_service.to_out(c) for c in command_service.pending_for(db, device.id)],
        others_today=device_service.usage_elsewhere_today(db, ctx, device),
    )
