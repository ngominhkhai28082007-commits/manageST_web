"""Kiểm chữ ký chính sách (đề F4.3): agent từ chối bản chính sách không khớp chữ ký của máy chủ.

Bản sao giống hệt `server/ogk_server/integrity.py` (trừ phần suy ra khóa, việc của máy chủ); hai bên phải cho ra cùng
một chữ ký cho cùng một chính sách, có test dùng chung một vectơ mẫu."""

from __future__ import annotations

import hashlib
import hmac
import json


def canonical(payload: dict) -> bytes:
    """Một cách viết duy nhất cho cùng nội dung: khóa sắp theo thứ tự, không khoảng trắng, giữ nguyên chữ tiếng Việt."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sign(key: bytes, payload: dict) -> str:
    return hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()


def verify(key: bytes, payload: dict, signature: str | None) -> bool:
    # compare_digest so sánh hết chuỗi mới trả lời, nên không lộ "đúng được mấy ký tự đầu" qua thời gian phản hồi.
    return signature is not None and hmac.compare_digest(sign(key, payload), signature)
