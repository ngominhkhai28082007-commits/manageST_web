"""Ghép nối máy trẻ: trẻ nhập mã 8 ký tự, ĐỌC những gì app thu thập, rồi TỰ quyết định đồng ý hay không (Quy định 4).
Chỉ khi trẻ đồng ý máy chủ mới trao token, và agent mới có thể gửi bất cứ thứ gì."""

from __future__ import annotations

import unicodedata
from collections.abc import Callable

from .api import ServerClient
from .store import LocalStore
from .tls import require_https


def consent_text(claim: dict) -> str:
    """Nội dung trẻ phải đọc trước khi đồng ý. Lấy nguyên từ máy chủ, cùng nguồn với màn đồng thuận trên web."""
    lines = [f"Bố mẹ muốn quản lý thời gian dùng máy “{claim['deviceName']}” cùng {claim['childName']}.", "", "Bố mẹ sẽ THẤY:"]
    lines += [f"  - {item}" for item in claim["collected"]]
    lines += ["", "Bố mẹ sẽ KHÔNG thấy:"]
    lines += [f"  - {item}" for item in claim["notCollected"]]
    lines += ["", "Bạn có thể gửi yêu cầu thu hồi đồng thuận hoặc tự gỡ app bất cứ lúc nào."]
    return "\n".join(lines)


def is_agreement(answer: str) -> bool:
    """Chỉ chữ "đồng ý" gõ ra rõ ràng mới tính. Để trống, hay gõ gì khác, đều là KHÔNG đồng ý."""
    plain = unicodedata.normalize("NFD", answer.strip().lower().replace("đ", "d"))
    return "".join(ch for ch in plain if unicodedata.category(ch) != "Mn") == "dong y"


async def pair(client: ServerClient, store: LocalStore, code: str, ask: Callable[[dict], bool]) -> bool:
    """True nếu trẻ đồng ý và máy đã được ghép nối. `ask` nhận nội dung đồng thuận, trả về lựa chọn của trẻ.
    Máy chủ phải dùng HTTPS (trừ khi chạy ngay trên máy này); chứng chỉ `client` đang ghim được lưu lại cho mọi lần sau (đề F5.3)."""
    require_https(client.base_url)
    claim = await client.claim(code)
    agreed = ask(claim)
    reply = await client.consent(claim["claimToken"], agreed)  # không đồng ý cũng báo lên, để phụ huynh thấy
    if not agreed or not reply["agreed"]:
        return False
    # Sổ tay chỉ giữ token làm mới; token truy cập 15 phút chỉ nằm trong bộ nhớ (đề F5.4).
    store.save_credentials(client.base_url, reply["deviceId"], reply["refreshToken"], client.server_cert)
    return True
