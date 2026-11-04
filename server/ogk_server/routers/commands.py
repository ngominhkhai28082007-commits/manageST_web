"""/commands: lệnh từ phụ huynh xuống máy trẻ. Hai phía dùng chung đường dẫn nhưng khác cách xác thực:
phụ huynh (token đăng nhập) xem, hủy, gửi lại; agent (token thiết bị) lấy lệnh đang chờ và xác nhận từng nấc."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, Command, Device
from ..schemas import AckIn, CommandOut
from ..services import commands as command_service

router = APIRouter(prefix="/commands", tags=["commands"])


@router.get("/pending", response_model=list[CommandOut])
def pending(device: Device = Depends(active_device), db: Session = Depends(get_db)) -> list[CommandOut]:
    return [command_service.to_out(c) for c in command_service.pending_for(db, device.id)]


@router.post("/{command_id}/ack", response_model=CommandOut)
def ack(
    command_id: str,
    body: AckIn,
    device: Device = Depends(active_device),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> CommandOut:
    command = db.get(Command, command_id)
    if command is None or command.device_id != device.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lệnh này.")
    return command_service.to_out(command_service.acknowledge(db, ctx, device, command, body.state))


@router.get("", response_model=list[CommandOut])
def list_for_child(
    child_id: str = Query(alias="childId"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    limit: int = 50,
) -> list[CommandOut]:
    """Các lệnh gần đây của các máy của một trẻ, mới nhất trước (để hiện tiến trình "Đã gửi -> Đã nhận -> Đã áp dụng")."""
    child = owned_child(db, account, child_id)
    ids = [d.id for d in child.devices]
    rows = db.scalars(
        select(Command).where(Command.device_id.in_(ids)).order_by(Command.created_at.desc(), Command.id.desc()).limit(min(max(limit, 1), 200))
    )
    return [command_service.to_out(c) for c in rows]


def _owned_command(db: Session, account: Account, command_id: str) -> tuple[Command, Device]:
    command = db.get(Command, command_id)
    device = db.get(Device, command.device_id) if command else None
    if command is None or device is None or device.child.account_id != account.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy lệnh này.")
    return command, device


@router.post("/{command_id}/cancel", response_model=CommandOut)
def cancel(command_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db)) -> CommandOut:
    command, _ = _owned_command(db, account, command_id)
    command_service.cancel(db, command)
    return command_service.to_out(command)


@router.post("/{command_id}/retry", response_model=CommandOut)
def retry(
    command_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> CommandOut:
    command, device = _owned_command(db, account, command_id)
    command_service.retry(db, ctx, device, command)
    return command_service.to_out(command)
