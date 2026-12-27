"""/sync: "ảnh chụp trạng thái" cho giao diện web, và việc máy trẻ tự gỡ app.

Giao diện web giữ dữ liệu theo một hình dạng cố định (AppState). Thay vì bắt web gọi hàng chục API nhỏ rồi tự ghép,
hai endpoint này trả sẵn đúng hình dạng đó. Web chỉ việc hỏi lại định kỳ (polling) và vẽ.

- `GET /sync/parent`: phụ huynh đang đăng nhập thấy gì.
- `GET /sync/device`: máy của trẻ thấy gì. Trẻ nhận CÙNG nguồn dữ liệu về chính mình (Quy định 4).

Mọi giờ trả ra là giờ địa phương của gia đình, không có chữ Z ("2026-10-22T20:30:00"), vì giao diện hiểu chuỗi như vậy.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit, categories
from ..clock import aware
from ..context import AppContext
from ..deps import active_device, current_account, current_device, get_ctx, get_db
from ..models import Account, AuditEntry, Child, Command, Deletion, Device, Mission, Pairing, Policy, Request, UsageEvent
from ..schemas import ParentUninstallIn
from ..services import devices as device_service
from ..services import policy as policy_service
from ..services import reports as report_service
from ..event_types import APP_USAGE, DOMAIN_USAGE
from .auth import confirm_parent_on_child_device

router = APIRouter(tags=["sync"])

#: Giới hạn số dòng trả về, để một lần hỏi không bao giờ nặng.
MAX_REQUESTS = 200
MAX_COMMANDS = 100
MAX_AUDIT = 300
#: Mã ghép nối vừa tạo xong còn hiện trong ngần này giờ (để phụ huynh thấy bước "Xong").
PAIRING_VISIBLE_HOURS = 1


def local_iso(ctx: AppContext, moment: datetime | None) -> str | None:
    """Thời điểm UTC trong cơ sở dữ liệu -> giờ địa phương của gia đình, không có múi giờ."""
    if moment is None:
        return None
    return ctx.clock.local(aware(moment)).strftime("%Y-%m-%dT%H:%M:%S")


def _compact(row: dict) -> dict:
    """Bỏ các trường rỗng: giao diện coi "không có" là vắng mặt chứ không phải null."""
    return {k: v for k, v in row.items() if v is not None}


def _device(ctx: AppContext, device: Device) -> dict:
    return {
        "id": device.id,
        "childId": device.child_id,
        "name": device.name,
        "os": device.os,
        "status": device_service.effective_status(ctx, device),
        "lastSeen": local_iso(ctx, device.last_seen) or "",
        "consent": _compact({"parentAt": local_iso(ctx, device.parent_consent_at), "childAt": local_iso(ctx, device.child_consent_at)}),
        "parentLocked": bool(device.parent_locked),
        **_compact({"pausedUntil": local_iso(ctx, device_service.paused_until(ctx, device))}),
    }


def _policy(ctx: AppContext, policy: Policy) -> dict:
    return {**policy.data, "bonusToday": policy_service.bonus_for(policy, ctx.clock.today())}


def _request(ctx: AppContext, r: Request) -> dict:
    return _compact(
        {
            "id": r.id,
            "childId": r.child_id,
            "deviceId": r.device_id or "",
            "kind": r.kind,
            "createdAt": local_iso(ctx, r.created_at),
            "minutes": r.minutes,
            "appId": r.app_id,
            "domain": r.domain,
            "reason": r.reason,
            "note": r.note,
            "status": r.status,
            "decidedAt": local_iso(ctx, r.decided_at),
            "grantedMinutes": r.granted_minutes,
            "parentMessage": r.parent_message,
            "commandId": r.command_id,
        }
    )


def _command(ctx: AppContext, c: Command) -> dict:
    payload = c.payload or {}
    return _compact(
        {
            "id": c.id,
            "deviceId": c.device_id,
            "kind": c.kind,
            "state": c.state,
            "createdAt": local_iso(ctx, c.created_at),
            "appliedAt": local_iso(ctx, c.applied_at),
            "requestId": c.request_id,
            "minutes": payload.get("minutes"),
            "appId": payload.get("appId"),
            "domain": payload.get("domain"),
        }
    )


def _usage(db: Session, ctx: AppContext, child_ids: list[str], days: int) -> dict[str, list[dict]]:
    since = ctx.clock.today() - timedelta(days=days - 1)
    rows = db.execute(
        select(UsageEvent.child_id, UsageEvent.local_date, UsageEvent.type, UsageEvent.subject, func.sum(UsageEvent.duration_sec))
        .where(UsageEvent.child_id.in_(child_ids), UsageEvent.local_date >= since, UsageEvent.type.in_((APP_USAGE, DOMAIN_USAGE)))
        .group_by(UsageEvent.child_id, UsageEvent.local_date, UsageEvent.type, UsageEvent.subject)
        .order_by(UsageEvent.local_date)
    ).all()
    by_day: dict[str, dict[str, dict]] = defaultdict(dict)
    for child_id, day, kind, name, seconds in rows:
        entry = by_day[child_id].setdefault(day.isoformat(), {"date": day.isoformat(), "byApp": {}, "byDomain": {}})
        entry["byApp" if kind == APP_USAGE else "byDomain"][name] = int(seconds) // 60
    for child_id in child_ids:
        for day, count in report_service.blocked_by_day(db, child_id, since).items():
            by_day[child_id].setdefault(day.isoformat(), {"date": day.isoformat(), "byApp": {}, "byDomain": {}})["blocked"] = count
    for days_of_child in by_day.values():  # ngày chỉ có sự kiện bị chặn cũng phải đứng đúng thứ tự
        for key in sorted(days_of_child):
            days_of_child[key] = days_of_child.pop(key)
    return {cid: list(by_day[cid].values()) for cid in child_ids}


def _pairing(db: Session, ctx: AppContext, children: list[Child]) -> dict | None:
    """Mã ghép nối mới nhất của tài khoản còn đáng hiện ra (đang chờ, hoặc vừa xong)."""
    oldest = ctx.clock.db_now() - timedelta(hours=PAIRING_VISIBLE_HOURS)
    row = db.scalars(
        select(Pairing)
        .join(Device)
        .where(Device.child_id.in_([c.id for c in children]), Device.created_at >= oldest)
        .order_by(Device.created_at.desc(), Device.id.desc())
        .limit(1)
    ).first()
    if row is None:
        return None
    return {
        "code": row.code,
        "expiresAt": local_iso(ctx, row.expires_at),
        "childId": row.device.child_id,
        "deviceId": row.device_id,
        "state": row.state,
    }


def build_state(db: Session, ctx: AppContext, children: list[Child], devices: list[Device], *, usage_days: int, parent_view: bool) -> dict:
    """Dựng AppState cho một danh sách trẻ và thiết bị. Phụ huynh và máy trẻ dùng chung hàm này."""
    child_ids = [c.id for c in children]
    device_ids = [d.id for d in devices]
    policies = {c.id: _policy(ctx, policy_service.ensure(db, c)) for c in children}

    requests = db.scalars(
        select(Request).where(Request.child_id.in_(child_ids)).order_by(Request.created_at.desc(), Request.id.desc()).limit(MAX_REQUESTS)
    )
    commands = db.scalars(
        select(Command).where(Command.device_id.in_(device_ids)).order_by(Command.created_at.desc(), Command.id.desc()).limit(MAX_COMMANDS)
    )
    entries = list(
        db.scalars(select(AuditEntry).where(AuditEntry.child_id.in_(child_ids)).order_by(AuditEntry.id.desc()).limit(MAX_AUDIT))
    )
    deletions = db.scalars(select(Deletion).where(Deletion.child_id.in_(child_ids)).order_by(Deletion.started_at))
    missions = db.scalars(
        select(Mission).where(Mission.child_id.in_(child_ids), Mission.status != "cancelled").order_by(Mission.created_at.desc(), Mission.id.desc()).limit(MAX_REQUESTS)
    )

    return {
        "version": 1,
        "now": local_iso(ctx, ctx.clock.db_now()),
        "accounts": [],
        "selectedChildId": child_ids[0] if child_ids else "",
        "children": [{"id": c.id, "name": c.name, "birthYear": c.birth_year} for c in children],
        "devices": [_device(ctx, d) for d in devices],
        "policies": policies,
        # Bảng phân loại tên miền (đề F2.4): web xếp nhóm bằng đúng bảng agent dùng.
        "domainCategories": categories.table(),
        "usage": _usage(db, ctx, child_ids, usage_days),
        "requests": [_request(ctx, r) for r in requests],
        "commands": [_command(ctx, c) for c in commands],
        # Nhiệm vụ có thưởng giờ (đề F1, điểm cộng): trẻ và phụ huynh thấy cùng một danh sách.
        "missions": [
            _compact(
                {
                    "id": m.id, "childId": m.child_id, "title": m.title, "minutes": m.minutes, "status": m.status,
                    "createdAt": local_iso(ctx, m.created_at), "doneAt": local_iso(ctx, m.done_at), "decidedAt": local_iso(ctx, m.decided_at),
                }
            )
            for m in missions
        ],
        # Giao diện đọc nhật ký theo thứ tự cũ -> mới. IP chỉ đi cùng gói của phụ huynh (Quy định 4: máy trẻ không nhận IP).
        "audit": [
            _compact({"id": str(e.id), "at": local_iso(ctx, e.at), "actor": e.actor, "childId": e.child_id, "action": e.action, "detail": e.detail, "ip": e.ip if parent_view else None})
            for e in reversed(entries)
        ],
        "deletions": [
            _compact(
                {
                    "childId": d.child_id,
                    "startedAt": local_iso(ctx, d.started_at),
                    "serverDoneAt": local_iso(ctx, d.server_done_at),
                    "commandId": d.command_id,
                }
            )
            for d in deletions
        ],
        **({"pairing": p} if parent_view and (p := _pairing(db, ctx, children)) else {}),
    }


@router.get("/sync/parent")
def sync_parent(
    usage_days: int = Query(7, alias="usageDays", ge=1, le=90),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> dict:
    """Trạng thái cho dashboard phụ huynh.

    Mặc định chỉ kèm 7 ngày sử dụng (đủ cho Tổng quan). Muốn xem 30 ngày thì phải mở Báo cáo, và việc mở Báo cáo
    (`GET /reports/{childId}`) đã được ghi vào nhật ký cho trẻ thấy; không có đường nào lấy nhiều dữ liệu hơn mà không để lại dấu vết."""
    children = list(db.scalars(select(Child).where(Child.account_id == account.id).order_by(Child.created_at, Child.id)))
    devices = list(
        db.scalars(
            select(Device).where(Device.child_id.in_([c.id for c in children])).order_by(Device.created_at, Device.id)
        )
    )
    state = build_state(db, ctx, children, devices, usage_days=usage_days, parent_view=True)
    account_row = {"phone": account.phone or "", "username": account.username, "displayName": account.display_name}
    if account.google_email:
        account_row["googleEmail"] = account.google_email
    state["accounts"] = [account_row]
    state["sessionUser"] = account.username
    return state


@router.get("/sync/device")
def sync_device(device: Device = Depends(current_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> dict:
    """Trạng thái cho máy của trẻ: chỉ trẻ này, chỉ máy này. Cùng hàm dựng với phụ huynh nên không thể khác nhau.

    Máy đã bị thu hồi hoặc đã gỡ vẫn ĐỌC được trạng thái của chính nó (để hiện đúng "Đã thu hồi đồng thuận"), nhưng mọi
    đường GHI (events, heartbeat, requests...) đều đã bị chặn 403. Máy ngừng ghi dữ liệu ngay; chỉ còn xem lại được."""
    return build_state(db, ctx, [device.child], [device], usage_days=30, parent_view=False)


@router.post("/devices/self/uninstall", status_code=204)
def uninstall_self(device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> None:
    """Trẻ tự gỡ app (Quy định 4: trẻ gỡ được, không ai chặn). Máy ngừng được quản lý ngay."""
    device_service.stop_managing(db, ctx, device, status_after="uninstalled")
    audit.record(db, ctx.clock, actor="child", child_id=device.child_id, action="Gỡ app", detail=device.name)


@router.post("/devices/self/uninstall-by-parent", status_code=204)
def uninstall_by_parent(
    body: ParentUninstallIn, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> None:
    """Phụ huynh gỡ app ngay trên máy trẻ bằng mật khẩu của mình (đề F4.5). Đây là đường thêm: trẻ tự gỡ vẫn không cần mật khẩu."""
    confirm_parent_on_child_device(db, ctx, device.child.account, body.password, body.totp_code)
    device_service.stop_managing(db, ctx, device, status_after="uninstalled")
    audit.record(
        db, ctx.clock, actor="parent", child_id=device.child_id, action="Gỡ app bằng mật khẩu phụ huynh", detail=device.name, from_child_device=True
    )
