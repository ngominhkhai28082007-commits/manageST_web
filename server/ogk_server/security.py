"""Băm mật khẩu và bí mật, tạo và kiểm tra token thiết bị.

Không tự chế mật mã: mật khẩu dùng scrypt của thư viện chuẩn; phiên phụ huynh nằm ở `sessions.py` (mã ngẫu nhiên, lưu bản băm). Thiết bị có cặp token (đề F5.4):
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


#: Bảng chữ của mã ghép nối (đề mục 4.3 P1: 8 ký tự): chữ in hoa và số, bỏ những ký tự dễ đọc nhầm khi bố mẹ đọc cho trẻ
#: (0 và O, 1 và I và L, U dễ lẫn với V). 30 ký tự, 8 vị trí: khoảng 6,6 × 10^11 mã.
PAIRING_ALPHABET = "ABCDEFGHJKMNPQRSTVWXYZ23456789"
PAIRING_LENGTH = 8


def new_pairing_code() -> str:
    return "".join(secrets.choice(PAIRING_ALPHABET) for _ in range(PAIRING_LENGTH))


def normalize_pairing_code(raw: str) -> str:
    """Trẻ gõ "abcd-efgh" hay "ABCD EFGH" đều là một mã: bỏ khoảng trắng và gạch, viết hoa."""
    return "".join(ch for ch in raw.upper() if ch not in " -")


def new_six_digits() -> str:
    return f"{secrets.randbelow(900000) + 100000}"

