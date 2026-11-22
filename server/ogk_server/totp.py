"""Mã một lần theo thời gian (TOTP, RFC 6238) cho xác thực hai bước của phụ huynh (đề F5.1, điểm cộng).

Chỉ dùng thư viện chuẩn (`hmac`, `hashlib`): HMAC-SHA1, bước 30 giây, 6 chữ số, đúng mặc định mà Google Authenticator, Microsoft
Authenticator và các ứng dụng tương tự hiểu. Chấp nhận lệch một bước (±30 giây) vì đồng hồ điện thoại và máy chủ không bao giờ khớp hẳn,
và không cho dùng lại một mã đã dùng (bước đã khớp phải lớn hơn bước dùng lần trước).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import struct
from datetime import datetime
from urllib.parse import quote

STEP_SECONDS = 30
DIGITS = 6
#: Số bước lệch được chấp nhận về mỗi phía.
DRIFT_STEPS = 1
ISSUER = "Giờ Xanh"


def new_secret() -> str:
    """160 bit ngẫu nhiên (độ dài khóa RFC 4226 khuyên dùng), viết bằng base32 không dấu "=" như các ứng dụng xác thực mong đợi."""
    return base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")


def code_at(secret: str, step: int) -> str:
    key = base64.b32decode(secret.upper() + "=" * (-len(secret) % 8))
    mac = hmac.new(key, struct.pack(">Q", step), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    number = (struct.unpack(">I", mac[offset : offset + 4])[0] & 0x7FFFFFFF) % 10**DIGITS
    return f"{number:0{DIGITS}d}"


def step_of(moment: datetime) -> int:
    return int(moment.timestamp()) // STEP_SECONDS


def match(secret: str, code: str, now: datetime, last_step: int | None = None) -> int | None:
    """Bước thời gian mà mã khớp, hoặc None. Mã của bước đã dùng (hay cũ hơn) bị từ chối để mã bị nhìn trộm không dùng lại được."""
    code = "".join(code.split())
    if len(code) != DIGITS or not code.isdigit():
        return None
    current = step_of(now)
    for step in range(current - DRIFT_STEPS, current + DRIFT_STEPS + 1):
        if (last_step is None or step > last_step) and hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def provisioning_uri(secret: str, account_name: str) -> str:
    """Đường dẫn otpauth:// để ứng dụng xác thực tự điền (mở trên điện thoại, hay biến thành mã QR)."""
    label = quote(f"{ISSUER}:{account_name}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(ISSUER)}&algorithm=SHA1&digits={DIGITS}&period={STEP_SECONDS}"
