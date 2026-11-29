"""Lệnh từ phụ huynh xuống máy trẻ: tạo, xác nhận từng nấc, hủy, gửi lại, và việc xảy ra khi lệnh được áp dụng."""

from __future__ import annotations

from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import to_iso
from ..context import AppContext
from ..models import Command, Device, Policy
from ..schemas import CommandOut
from . import event_log
from . import policy as policy_service

OPEN = ("sent", "received")
#: Lệnh cho phép vượt quy tắc: áp dụng xong thì ghi sự kiện override_granted.
OVERRIDES = ("grant-time", "open-app", "open-site", "unlock", "pause")

# Nấc nào được chuyển sang nấc nào. Máy trẻ xác nhận từng nấc; không cho nhảy lùi hay làm lại lệnh đã xong.
_TRANSITIONS = {
    "sent": {"received", "applied", "failed"},
    "received": {"applied", "failed"},
}


def to_out(command: Command) -> CommandOut:
    return CommandOut(
        id=command.id,
        device_id=command.device_id,
        kind=command.kind,
        state=command.state,
        created_at=to_iso(command.created_at) or "",
        applied_at=to_iso(command.applied_at),
        request_id=command.request_id,
        payload=command.payload or {},
    )


def create(
    db: Session,
    ctx: AppContext,
    device: Device,
    kind: str,
    payload: dict | None = None,
    request_id: str | None = None,
    *,
    already_applied: bool = False,
) -> Command:
    now = ctx.clock.db_now()
    command = Command(
        device_id=device.id,
        kind=kind,
        state="applied" if already_applied else "sent",
        created_at=now,
        applied_at=now if already_applied else None,
        request_id=request_id,
        payload=payload or {},
    )
    db.add(command)
    db.flush()
    if not already_applied:
        ctx.ws.notify(device.id, {"type": "command", "commandId": command.id, "kind": kind})
    return command


def pending_for(db: Session, device_id: str) -> list[Command]:
    return list(
        db.scalars(
            select(Command).where(Command.device_id == device_id, Command.state.in_(OPEN)).order_by(Command.created_at, Command.id)
        )
    )


def cancel_open_for(db: Session, device_id: str) -> None:
    """Máy ngừng được quản lý (thu hồi, gỡ) thì mọi lệnh còn đang đi đều vô nghĩa."""
    for command in pending_for(db, device_id):
        command.state = "cancelled"


def acknowledge(db: Session, ctx: AppContext, device: Device, command: Command, new_state: str) -> Command:
    if command.device_id != device.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lệnh này.")
    if new_state not in _TRANSITIONS.get(command.state, set()):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Lệnh đang ở nấc “{command.state}”, không chuyển sang “{new_state}” được.")
    command.state = new_state
    if new_state == "applied":
        command.applied_at = ctx.clock.db_now()
        apply_effects(db, ctx, device, command)
    return command


def apply_effects(db: Session, ctx: AppContext, device: Device, command: Command) -> None:
    """Việc máy trẻ làm khi một lệnh được áp dụng xong, phản chiếu vào dữ liệu trên máy chủ."""
    policy = db.get(Policy, device.child_id)
    today = ctx.clock.today()
    if command.kind in OVERRIDES:
        # Đề F3.1: phụ huynh cho vượt quy tắc và máy đã áp dụng (cộng giờ, cho mở ứng dụng hay trang web, mở khóa).
        payload = command.payload or {}
        event_log.record(
            db, ctx, device, type="override_granted", subject=event_log.subject_of(command.kind, payload.get("appId"), payload.get("domain")),
            duration_sec=int(payload.get("minutes") or 0) * 60, key=command.id,
        )
    if command.kind == "grant-time" and policy is not None and not _grant_already_counted(db, command):
        policy_service.add_bonus(policy, int(command.payload.get("minutes", 0)), today)
    elif command.kind == "open-site" and policy is not None:
        domain = command.payload.get("domain")
        if domain:
            policy_service.replace_data(policy, policy_service.open_site(policy.data, domain))
    elif command.kind == "delete-data":
        audit.record(db, ctx.clock, actor="system", child_id=device.child_id, action="Máy trẻ đã xóa dữ liệu", detail=device.name)
    elif command.kind == "policy":
        audit.record(db, ctx.clock, actor="system", child_id=device.child_id, action="Gửi chính sách mới", detail=device.name)
    elif command.kind in ("lock-now", "unlock"):
        device.parent_locked = command.kind == "lock-now"
    elif command.kind == "pause":
        device.paused_until = ctx.clock.db_now() + timedelta(minutes=int((command.payload or {}).get("minutes", 0)))
    elif command.kind == "resume":
        device.paused_until = None


def _grant_already_counted(db: Session, command: Command) -> bool:
    """Một lần cộng giờ gửi tới nhiều máy của trẻ (cùng `grantId`): máy chủ chỉ cộng khi máy đầu tiên áp dụng."""
    grant_id = (command.payload or {}).get("grantId")
    if not grant_id:
        return False
    siblings = db.scalars(
        select(Command).where(
            Command.kind == "grant-time", Command.state == "applied", Command.id != command.id, Command.created_at == command.created_at
        )
    )
    return any((other.payload or {}).get("grantId") == grant_id for other in siblings)


def cancel(db: Session, command: Command) -> None:
    """Hủy chỉ được khi máy trẻ chưa nhận (nấc "Đã gửi")."""
    if command.state != "sent":
        raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ hủy được lệnh máy trẻ chưa nhận.")
    command.state = "cancelled"


def retry(db: Session, ctx: AppContext, device: Device | None, command: Command) -> None:
    if command.state != "failed":
        raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ gửi lại được lệnh đã thất bại.")
    if device is None or device.status not in ("online", "offline"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này không còn được quản lý nên không gửi lại được.")
    command.state = "sent"
    command.applied_at = None
    ctx.ws.notify(device.id, {"type": "command", "commandId": command.id, "kind": command.kind})
