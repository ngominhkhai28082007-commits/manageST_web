"""Mã dự phòng cho xác thực hai bước: mỗi mã dùng được một lần khi mất điện thoại (đề F5.1, điểm cộng).

10 mã, mỗi mã 10 ký tự (khoảng 50 bit) bỏ các ký tự dễ nhầm (O, 0, I, 1, L) để gõ tay không sai. Máy chủ chỉ lưu bản băm HMAC-SHA256
(khóa là khóa bí mật của máy chủ), nên đọc cơ sở dữ liệu cũng không lấy lại được mã. Mã đủ dài và ngẫu nhiên nên băm nhanh là đủ; việc dò
mã bị chặn bởi giới hạn 5 lần sai như mã 6 số.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Account, BackupCode

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
COUNT = 10
LENGTH = 10


def new_codes() -> list[str]:
    """Mã hiển thị dạng "ABCDE-FGHJK" để dễ đọc."""
    codes = ["".join(secrets.choice(ALPHABET) for _ in range(LENGTH)) for _ in range(COUNT)]
    return [f"{c[:5]}-{c[5:]}" for c in codes]


def normalize(code: str) -> str:
    return "".join(ch for ch in code.upper() if ch.isalnum())


def looks_like(code: str) -> bool:
    """Mã TOTP có 6 chữ số, mã dự phòng có 10 ký tự: nhìn độ dài là biết người dùng gõ loại nào."""
    return len(normalize(code)) == LENGTH


def _digest(secret_key: str, code: str) -> str:
    return hmac.new(secret_key.encode(), normalize(code).encode(), hashlib.sha256).hexdigest()


def replace_all(secret_key: str, account: Account, now: datetime) -> list[str]:
    """Xóa các mã cũ, tạo bộ mới. Trả về mã gốc đúng một lần: sau đó chỉ còn bản băm."""
    account.backup_codes.clear()
    codes = new_codes()
    account.backup_codes.extend(BackupCode(code_hash=_digest(secret_key, c), created_at=now) for c in codes)
    return codes


def use(db: Session, secret_key: str, account: Account, code: str, now: datetime) -> bool:
    """Đánh dấu đã dùng nếu mã đúng và chưa dùng."""
    wanted = _digest(secret_key, code)
    row = db.scalars(select(BackupCode).where(BackupCode.account_id == account.id, BackupCode.used_at.is_(None))).all()
    for item in row:
        if hmac.compare_digest(item.code_hash, wanted):
            item.used_at = now
            return True
    return False


def remaining(account: Account) -> int:
    return sum(1 for c in account.backup_codes if c.used_at is None)
