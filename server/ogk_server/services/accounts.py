"""Xóa tài khoản phụ huynh cùng mọi dữ liệu của các con (quyền xóa của chủ dữ liệu, Quy định 4)."""

from __future__ import annotations

from sqlalchemy import delete
from sqlalchemy.orm import Session

from .. import sessions
from ..context import AppContext
from ..models import Account, AuditEntry, Deletion
from . import devices as device_service


def delete_account(db: Session, ctx: AppContext, account: Account) -> None:
    """Máy trẻ đang được quản lý nhận chuông thu hồi nên ngừng ghi ngay (như lúc gỡ máy), rồi xóa hết: trẻ, máy, chính sách, sự kiện, yêu cầu,
    lệnh, nhiệm vụ và phiên đăng nhập đi theo tài khoản (khóa ngoại xóa dây chuyền). Nhật ký và bản ghi "xóa dữ liệu" gắn với trẻ qua mã
    chứ không qua khóa ngoại nên xóa riêng, để không còn dấu vết nào của gia đình trong cơ sở dữ liệu."""
    child_ids = [child.id for child in account.children]
    for child in account.children:
        for device in child.devices:
            if device.status in device_service.ACTIVE:
                device_service.stop_managing(db, ctx, device, status_after="uninstalled")
    if child_ids:
        db.execute(delete(AuditEntry).where(AuditEntry.child_id.in_(child_ids)))
        db.execute(delete(Deletion).where(Deletion.child_id.in_(child_ids)))
    sessions.end_all(db, account)
    db.flush()
    db.delete(account)
