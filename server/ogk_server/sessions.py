"""Phiên đăng nhập của phụ huynh (đề F5.2): lưu phía máy chủ, cookie HttpOnly, chống CSRF, đăng xuất là hủy thật.

- Đăng nhập tạo một dòng `parent_sessions` (chỉ lưu SHA-256 của mã phiên) hạn `OGK_TOKEN_HOURS` (12 giờ), và đặt hai cookie:
  `ogk_session` (HttpOnly: JavaScript không đọc được, mã độc chèn vào trang không lấy được phiên; SameSite=Lax; Secure khi chạy thật)
  và `ogk_csrf` (đọc được, để web gửi lại trong header `X-CSRF-Token`).
- Mọi thao tác ghi (POST, PUT, PATCH, DELETE) đi bằng cookie phải có `X-CSRF-Token` khớp phiên: trang lạ có thể khiến trình duyệt gửi
  kèm cookie nhưng không đọc được mã này (double-submit gắn với phiên).
- Đăng xuất xóa dòng phiên: mã phiên cũ vô dụng ngay, kể cả khi đã bị chép. Đổi mật khẩu xóa mọi phiên của tài khoản.
- Gọi bằng `Authorization: Bearer <mã phiên>` (công cụ, test) vẫn được, không cần CSRF vì trình duyệt không tự gửi header này."""

from __future__ import annotations

import hmac
import secrets
from datetime import timedelta

from fastapi import HTTPException, Request, Response, status
from sqlalchemy import delete
from sqlalchemy.orm import Session

from .clock import aware
from .context import AppContext
from .models import Account, ParentSession
from .security import hash_secret

COOKIE = "ogk_session"
CSRF_COOKIE = "ogk_csrf"
CSRF_HEADER = "x-csrf-token"
#: Tiền tố mã phiên phụ huynh. Khác "ogk_"/"ogka_" của thiết bị nên hai loại không bao giờ lẫn nhau.
PREFIX = "ogs_"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def start(db: Session, ctx: AppContext, account: Account, response: Response) -> tuple[str, str]:
    """Tạo phiên mới, đặt cookie, trả (mã phiên, mã CSRF)."""
    token, csrf = PREFIX + secrets.token_urlsafe(32), secrets.token_urlsafe(24)
    now = ctx.clock.db_now()
    db.add(ParentSession(id_hash=hash_secret(token), csrf_hash=hash_secret(csrf), account_id=account.id, epoch=account.token_epoch,
                         created_at=now, expires_at=now + timedelta(hours=ctx.settings.token_hours)))
    db.flush()
    max_age = ctx.settings.token_hours * 3600
    secure = ctx.settings.cookie_secure
    response.set_cookie(COOKIE, token, max_age=max_age, httponly=True, secure=secure, samesite="lax", path="/")
    response.set_cookie(CSRF_COOKIE, csrf, max_age=max_age, httponly=False, secure=secure, samesite="lax", path="/")
    return token, csrf


def _presented(request: Request) -> tuple[str | None, bool]:
    """(mã phiên, có phải lấy từ cookie không). Header Bearer được ưu tiên nếu có."""
    header = request.headers.get("authorization", "")
    scheme, _, value = header.partition(" ")
    if scheme.lower() == "bearer" and value.strip():
        return value.strip(), False
    cookie = request.cookies.get(COOKIE)
    return (cookie, True) if cookie else (None, False)


def account_for(request: Request, db: Session, ctx: AppContext) -> Account:
    token, from_cookie = _presented(request)
    expired = HTTPException(status.HTTP_401_UNAUTHORIZED, "Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.", headers={"WWW-Authenticate": "Bearer"})
    if not token or not token.startswith(PREFIX):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Cần đăng nhập.", headers={"WWW-Authenticate": "Bearer"})
    session = db.get(ParentSession, hash_secret(token))
    if session is None:
        raise expired
    account = db.get(Account, session.account_id)
    if account is None or aware(session.expires_at) <= ctx.clock.now() or session.epoch != account.token_epoch:
        db.delete(session)
        db.commit()  # dọn phiên hết hạn dù yêu cầu này trả lỗi
        raise expired
    if from_cookie and request.method not in SAFE_METHODS:
        sent = request.headers.get(CSRF_HEADER, "")
        if not sent or not hmac.compare_digest(hash_secret(sent), session.csrf_hash):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Yêu cầu thiếu mã chống giả mạo (CSRF). Hãy tải lại trang rồi thử lại.")
    return account


def end(request: Request, db: Session, response: Response) -> None:
    """Đăng xuất: xóa phiên phía máy chủ và xóa cookie."""
    token, _ = _presented(request)
    if token and token.startswith(PREFIX):
        db.execute(delete(ParentSession).where(ParentSession.id_hash == hash_secret(token)))
    response.delete_cookie(COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")


def end_all(db: Session, account: Account) -> None:
    """Đổi mật khẩu: mọi phiên của tài khoản mất hiệu lực."""
    db.execute(delete(ParentSession).where(ParentSession.account_id == account.id))
