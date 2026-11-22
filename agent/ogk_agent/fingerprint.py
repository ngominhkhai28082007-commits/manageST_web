"""Dấu vân tay của máy (đề mục 4.3 P1): gửi kèm mã ghép nối, rồi kèm mỗi lần làm mới token, để token chép sang máy khác vô dụng.

Là SHA-256 của mã máy Windows (`MachineGuid`, sinh lúc cài Windows) cộng một chuỗi riêng của Giờ Xanh, băm ngay trên máy trẻ:
máy chủ không bao giờ thấy mã máy thật, và chuỗi băm này không dùng được để nhận ra máy ở dịch vụ nào khác. Không đọc thông tin
phần cứng, tên máy, tài khoản hay địa chỉ mạng (Quy định 4: chỉ thứ tối thiểu cần thiết)."""

from __future__ import annotations

import hashlib
import sys

SALT = "gio-xanh-device-v1:"


def from_machine_id(machine_id: str) -> str:
    return hashlib.sha256((SALT + machine_id.strip().lower()).encode()).hexdigest()


def machine_fingerprint() -> str | None:
    """None nếu không đọc được mã máy (không phải Windows): khi đó máy ghép nối không có dấu vân tay, như trước E3."""
    if sys.platform != "win32":
        return None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            value, _ = winreg.QueryValueEx(key, "MachineGuid")
    except OSError:
        return None
    return from_machine_id(str(value)) if value else None
