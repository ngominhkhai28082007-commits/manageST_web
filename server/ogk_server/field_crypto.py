"""Mã hóa trường nhạy cảm khi lưu (đề F5.5): AES-256-GCM của thư viện `cryptography`, không tự chế mật mã.

Trường nào cần tra cứu bằng phép so bằng (số điện thoại, email Google lúc đăng nhập) thì mã hóa **tất định**: nonce sinh từ HMAC của
chính giá trị (kiểu "IV tổng hợp", SIV), nên cùng một giá trị luôn ra cùng một bản mã và `WHERE phone = ?`, ràng buộc UNIQUE vẫn chạy.
Đổi lại, ai đọc được tệp cơ sở dữ liệu chỉ biết hai dòng có trùng nhau hay không, không biết giá trị. Trường khác (tên trẻ, tên phụ
huynh, tên máy) dùng nonce ngẫu nhiên. Mỗi cột có "mục đích" riêng làm dữ liệu kèm (AAD): bản mã của cột này dán sang cột khác thì
không giải mã được.

Khóa: `OGK_DATA_KEY` (base64 của 32 byte) nếu có, nếu không thì dẫn xuất từ `OGK_SECRET_KEY` (máy chủ đã từ chối khóa mặc định khi
không ở chế độ dev). Không có khóa nào viết cứng trong mã. **Mất hay đổi khóa là mất dữ liệu đã mã hóa**: đặt `OGK_DATA_KEY` một lần
khi chạy thật và giữ kỹ."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import Text, select, type_coerce, update
from sqlalchemy.engine import Engine
from sqlalchemy.types import TypeDecorator

#: Bản mã lưu dạng "enc1:" + base64(nonce 12 byte + bản mã + thẻ 16 byte). Giá trị không có tiền tố là dữ liệu cũ chưa mã hóa.
PREFIX = "enc1:"

_keys: tuple[bytes, bytes] | None = None


def configure(secret_key: str, data_key: str | None = None) -> None:
    """Gọi một lần lúc khởi động (`create_app`). Hai khóa con: một để mã hóa, một để sinh nonce tất định."""
    global _keys
    root = base64.b64decode(data_key) if data_key else hmac.new(secret_key.encode(), b"ogk-field-root-v1", hashlib.sha256).digest()
    if len(root) != 32:
        raise ValueError("OGK_DATA_KEY phải là base64 của đúng 32 byte (ví dụ: python -c \"import os,base64;print(base64.b64encode(os.urandom(32)).decode())\").")
    _keys = (hmac.new(root, b"enc", hashlib.sha256).digest(), hmac.new(root, b"siv", hashlib.sha256).digest())


def _current() -> tuple[bytes, bytes]:
    if _keys is None:
        from .config import Settings

        settings = Settings()
        configure(settings.secret_key, settings.data_key)
    return _keys  # type: ignore[return-value]


def encrypt(value: str, purpose: str, *, deterministic: bool) -> str:
    enc_key, siv_key = _current()
    data, aad = value.encode(), purpose.encode()
    nonce = hmac.new(siv_key, aad + b"\0" + data, hashlib.sha256).digest()[:12] if deterministic else os.urandom(12)
    return PREFIX + base64.b64encode(nonce + AESGCM(enc_key).encrypt(nonce, data, aad)).decode()


def decrypt(stored: str, purpose: str) -> str:
    if not stored.startswith(PREFIX):
        return stored  # dữ liệu cũ chưa mã hóa: `encrypt_plaintext` sẽ mã hóa lúc khởi động
    raw = base64.b64decode(stored[len(PREFIX):])
    return AESGCM(_current()[0]).decrypt(raw[:12], raw[12:], purpose.encode()).decode()


class Encrypted(TypeDecorator):
    """Cột chuỗi được mã hóa trong cơ sở dữ liệu, đọc ra là chữ thường. `lookup=True`: tất định, để so bằng được."""

    impl = Text
    cache_ok = True

    def __init__(self, purpose: str, *, lookup: bool = False) -> None:
        super().__init__()
        self.purpose = purpose
        self.lookup = lookup

    def process_bind_param(self, value, dialect):  # noqa: ANN001, ANN201
        if value is None or str(value).startswith(PREFIX):
            return value
        return encrypt(str(value), self.purpose, deterministic=self.lookup)

    def process_result_value(self, value, dialect):  # noqa: ANN001, ANN201
        return None if value is None else decrypt(value, self.purpose)


def encrypted_columns() -> list:
    from .db import Base

    return [column for table in Base.metadata.sorted_tables for column in table.columns if isinstance(column.type, Encrypted)]


def encrypt_plaintext(engine: Engine) -> int:
    """Mã hóa các giá trị còn lưu chữ thường (cơ sở dữ liệu từ trước F5.5). Chạy mỗi lần khởi động, không làm gì nếu đã mã hóa hết."""
    changed = 0
    with engine.begin() as conn:
        for column in encrypted_columns():
            table, raw = column.table, type_coerce(column, Text)
            key = list(table.primary_key.columns)
            rows = conn.execute(select(*key, raw.label("v")).where(raw.is_not(None), raw.not_like(PREFIX + "%"))).all()
            for row in rows:
                condition = [k == row[i] for i, k in enumerate(key)]
                conn.execute(update(table).where(*condition).values({column.name: row.v}))
                changed += 1
    return changed
