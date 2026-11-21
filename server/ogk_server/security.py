"""Băm mật khẩu, ký token phụ huynh, tạo và kiểm tra token thiết bị.

Không tự chế mật mã: mật khẩu dùng scrypt của thư viện chuẩn, token phụ huynh là JWT HS256. Thiết bị có cặp token (đề F5.4):
token làm mới `ogk_...` là chuỗi ngẫu nhiên dài, sống tới khi thu hồi, chỉ lưu bản băm SHA-256 và chỉ dùng để xin token truy cập;
token truy cập `ogka_...` là JWT HS256 hạn 15 phút, ký bằng khóa riêng cho thiết bị (dẫn xuất từ khóa bí mật), dùng cho mọi API.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta

import jwt

_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str | None) -> bool:
    """So khớp mật khẩu theo thời gian không đổi (chống đo thời gian để đoán). Tài khoản không có mật khẩu thì luôn sai."""
    if not stored:
        # Vẫn tốn thời gian băm một lần để người ngoài không phân biệt được "không có tài khoản" với "sai mật khẩu".
        hashlib.scrypt(password.encode(), salt=b"x" * 16, **_SCRYPT)
        return False
    try:
        scheme, salt_b64, digest_b64 = stored.split("$")
    except ValueError:
        return False
    if scheme != "scrypt":
        return False
    expected = base64.b64decode(digest_b64)
    actual = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), **_SCRYPT)
    return hmac.compare_digest(actual, expected)


def hash_secret(value: str) -> str:
    """Băm một chuỗi bí mật ngẫu nhiên dài (token thiết bị, mã nhận ghép nối). Không cần salt vì chuỗi đã đủ ngẫu nhiên."""
    return hashlib.sha256(value.encode()).hexdigest()


def new_device_token() -> str:
    return "ogk_" + secrets.token_urlsafe(32)


#: Tiền tố token truy cập của thiết bị. Token làm mới bắt đầu bằng "ogk_" nên hai loại không bao giờ lẫn nhau.
DEVICE_ACCESS_PREFIX = "ogka_"
DEVICE_REFRESH_PREFIX = "ogk_"


def _device_key(secret: str) -> bytes:
    """Khóa ký token truy cập của thiết bị, tách khỏi khóa ký token phụ huynh: token loại này không bao giờ giả được loại kia."""
    return hmac.new(secret.encode(), b"ogk-device-access-v1", hashlib.sha256).digest()


def make_device_access_token(secret: str, device_id: str, now: datetime, minutes: int) -> str:
    payload = {"sub": device_id, "typ": "device", "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=minutes)).timestamp())}
    return DEVICE_ACCESS_PREFIX + jwt.encode(payload, _device_key(secret), algorithm="HS256")


def decode_device_access_token(secret: str, token: str, now: datetime) -> str | None:
    """Mã thiết bị nếu token truy cập hợp lệ và chưa hết hạn (so với đồng hồ của ứng dụng), ngược lại None."""
    if not token.startswith(DEVICE_ACCESS_PREFIX):
        return None
    try:
        payload = jwt.decode(token[len(DEVICE_ACCESS_PREFIX):], _device_key(secret), algorithms=["HS256"],
                             options={"verify_exp": False, "verify_iat": False})
    except jwt.PyJWTError:
        return None
    if payload.get("typ") != "device" or int(payload.get("exp", 0)) < int(now.timestamp()):
        return None
    return payload.get("sub")


def new_claim_token() -> str:
    return secrets.token_urlsafe(24)


def new_six_digits() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def make_access_token(secret: str, account_id: str, epoch: int, now: datetime, hours: int) -> str:
    payload = {"sub": account_id, "epoch": epoch, "iat": int(now.timestamp()), "exp": int((now + timedelta(hours=hours)).timestamp())}
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(secret: str, token: str, now: datetime) -> dict | None:
    """Trả payload nếu token hợp lệ và chưa hết hạn, ngược lại None.

    Hạn (exp) được so với đồng hồ của ứng dụng, không phải đồng hồ hệ thống, để test tua giờ được; vì vậy tắt kiểm tra
    exp và iat có sẵn của thư viện (chúng dùng giờ hệ thống) và tự kiểm tra exp bên dưới."""
    try:
        payload = jwt.decode(token, secret, algorithms=["HS256"], options={"verify_exp": False, "verify_iat": False})
    except jwt.PyJWTError:
        return None
    if int(payload.get("exp", 0)) < int(now.timestamp()):
        return None
    return payload
