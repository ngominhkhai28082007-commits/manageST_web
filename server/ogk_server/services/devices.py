"""Thiết bị: trạng thái hiển thị, thu hồi, gỡ, và "máy đang dùng để gửi lệnh" của một trẻ."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import aware, to_iso
from ..context import AppContext
from ..models import Child, Device, Request
from ..schemas import DeviceOut
from . import commands as command_service

ACTIVE = ("online", "offline")


def effective_status(ctx: AppContext, device: Device) -> str:
    """Máy đang hoạt động nhưng quá lâu không có heartbeat thì hiện là ngoại tuyến."""
    if device.status not in ACTIVE:
        return device.status
    if device.last_seen is None:
        return "offline"
    silent = ctx.clock.now() - aware(device.last_seen)
    return "offline" if silent > timedelta(seconds=ctx.settings.offline_after_seconds) else "online"


def to_out(ctx: AppContext, device: Device) -> DeviceOut:
    return DeviceOut(
        id=device.id,
        child_id=device.child_id,
        name=device.name,
        os=device.os,
        status=effective_status(ctx, device),
        last_seen=to_iso(device.last_seen),
        parent_consent_at=to_iso(device.parent_consent_at),
        child_consent_at=to_iso(device.child_consent_at),
        parent_locked=bool(device.parent_locked),
        paused_until=to_iso(paused_until(ctx, device)),
    )


def paused_until(ctx: AppContext, device: Device) -> datetime | None:
    """Đang trong "tạm nghỉ của phụ huynh" thì trả lúc hết; đã hết thì None (không cần ai dọn cột)."""
    until = device.paused_until
    return until if until is not None and until > ctx.clock.db_now() else None


def primary_device(db: Session, child_id: str) -> Device | None:
    """Máy đang hoạt động đầu tiên của trẻ: nơi gửi lệnh."""
    return db.scalars(
        select(Device).where(Device.child_id == child_id, Device.status.in_(ACTIVE)).order_by(Device.created_at, Device.id)
    ).first()


def stop_managing(db: Session, ctx: AppContext, device: Device, *, status_after: str, requests_note: str = "cancelled") -> None:
    """Dừng quản lý một máy ngay lập tức: hủy lệnh đang đi và mọi yêu cầu đang chờ của máy đó."""
    device.status = status_after
    device.parent_locked = False  # máy không còn được quản lý thì không còn gì để khóa
    device.paused_until = None
    command_service.cancel_open_for(db, device.id)
    # Thu hồi không tạo lệnh chờ nên phải rung chuông riêng: agent đồng bộ ngay, biết mình bị 403 và ngừng ghi, thay vì chờ heartbeat kế tiếp.
    ctx.ws.notify(device.id, {"type": "revoked"})
    now = ctx.clock.db_now()
    for request in db.scalars(select(Request).where(Request.device_id == device.id, Request.status == "pending")):
        request.status = requests_note
        request.decided_at = now


def revoke(db: Session, ctx: AppContext, device: Device, *, actor: str, request: Request | None = None) -> None:
    """Thu hồi đồng thuận: máy ngừng ghi ngay (mọi cuộc gọi của máy sau đó bị từ chối 403, kể cả gửi sự kiện)."""
    stop_managing(db, ctx, device, status_after="revoked")
    command = command_service.create(db, ctx, device, "revoke", request_id=request.id if request else None, already_applied=True)
    if request is not None:
        request.status = "confirmed"
        request.decided_at = ctx.clock.db_now()
        request.command_id = command.id
    child: Child = device.child
    audit.record(
        db,
        ctx.clock,
        actor=actor,
        child_id=child.id,
        action="Xác nhận thu hồi" if request is not None else "Thu hồi đồng thuận",
        detail=device.name,
    )
