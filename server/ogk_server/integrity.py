"""Ký chính sách gửi xuống máy trẻ (đề F4.3): agent từ chối bản chính sách không khớp chữ ký.

Mỗi máy có một khóa riêng, suy ra từ khóa bí mật của máy chủ và mã máy, nên máy chủ không phải lưu thêm gì và
khóa của máy này không ký được chính sách cho máy khác. Agent giữ một bản sao khóa để kiểm khi đọc lại sổ tay.

Bản sao giống hệt nằm ở `agent/ogk_agent/integrity.py`; hai bên phải cho ra cùng một chữ ký cho cùng một chính sách
(có test dùng chung một vectơ mẫu)."""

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


def device_key(secret_key: str, device_id: str) -> bytes:
    """Khóa ký chính sách của một máy. Đổi OGK_SECRET_KEY thì mọi khóa đổi theo; agent sẽ tải lại khóa (xem agent)."""
    return hmac.new(secret_key.encode("utf-8"), b"ogk-policy-v1:" + device_id.encode("utf-8"), hashlib.sha256).digest()
