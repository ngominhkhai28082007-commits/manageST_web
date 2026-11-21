"""Các phụ thuộc dùng chung cho router: phiên làm việc, người gọi là phụ huynh nào, thiết bị nào."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from .context import AppContext
from .db import session_scope
from .models import Account, Child, Device
from .security import decode_access_token, decode_device_access_token

#: Trạng thái của thiết bị đang chạy và được phép gửi dữ liệu.
ACTIVE = ("online", "offline")


def get_ctx(request: Request) -> AppContext:
    return request.app.state.ctx


def get_db(ctx: AppContext = Depends(get_ctx)) -> Iterator[Session]:
    yield from session_scope(ctx.session_factory)


def _bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    scheme, _, value = header.partition(" ")
    return value.strip() if scheme.lower() == "bearer" and value.strip() else None


def _unauthorized(message: str = "Cần đăng nhập.") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, message, headers={"WWW-Authenticate": "Bearer"})


def current_account(request: Request, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> Account:
    token = _bearer(request)
    if not token or token.startswith("ogk"):  # token thiết bị (truy cập "ogka_" hay làm mới "ogk_") không bao giờ là phụ huynh
        raise _unauthorized()
    payload = decode_access_token(ctx.settings.secret_key, token, ctx.clock.now())
    if payload is None:
        raise _unauthorized("Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    account = db.get(Account, payload["sub"])
    # token_epoch tăng khi đổi mật khẩu: token cấp trước đó tự mất hiệu lực.
    if account is None or account.token_epoch != payload.get("epoch"):
        raise _unauthorized("Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.")
    return account


def device_for_access_token(db: Session, ctx: AppContext, token: str) -> Device | None:
    """Thiết bị của một token truy cập còn hạn. Mỗi lần gọi đều đọc lại thiết bị, nên thu hồi hay gỡ có hiệu lực ngay,
    không phải chờ token hết 15 phút (đó là "danh sách thu hồi" của đề F5.4: trạng thái của chính thiết bị)."""
    device_id = decode_device_access_token(ctx.settings.secret_key, token, ctx.clock.now())
    return db.get(Device, device_id) if device_id else None


def current_device(request: Request, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> Device:
    """Thiết bị gọi bằng token truy cập 15 phút. Hết hạn thì 401: agent xin token mới bằng token làm mới (POST /enroll/refresh)."""
    token = _bearer(request)
    if not token:
        raise _unauthorized("Thiếu token thiết bị.")
    device = device_for_access_token(db, ctx, token)
    if device is None:
        raise _unauthorized("Token truy cập không hợp lệ hoặc đã hết hạn. Hãy xin token mới.")
    return device


def active_device(device: Device = Depends(current_device)) -> Device:
    if device.status not in ACTIVE:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Thiết bị này đã ngừng được quản lý (thu hồi đồng thuận hoặc đã gỡ). Hãy ngừng ghi dữ liệu.",
        )
    return device


def owned_child(db: Session, account: Account, child_id: str) -> Child:
    """Trẻ phải thuộc tài khoản đang gọi. Không thuộc thì báo "không tìm thấy" (không tiết lộ trẻ đó có tồn tại)."""
    child = db.get(Child, child_id)
    if child is None or child.account_id != account.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trẻ này.")
    return child


def owned_device(db: Session, account: Account, device_id: str) -> Device:
    device = db.get(Device, device_id)
    if device is None or device.child.account_id != account.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy thiết bị này.")
    return device
