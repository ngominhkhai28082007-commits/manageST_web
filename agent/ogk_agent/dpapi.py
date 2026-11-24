"""Mã hóa bí mật trong sổ tay bằng DPAPI của Windows (đề F5.5): token của máy và khóa kiểm chữ ký chính sách.

Khóa do Windows giữ, không nằm trong mã nguồn hay sổ tay. Phạm vi máy (CRYPTPROTECT_LOCAL_MACHINE): chép agent.db sang máy khác thì
không giải mã được. Không dùng phạm vi người dùng vì sổ tay được chuyển từ tài khoản phụ huynh sang dịch vụ SYSTEM lúc cài (C3).
Lớp chặn trẻ đọc tệp trên chính máy này là ACL của thư mục (acl.py). Ngoài Windows thì giữ nguyên (chỉ để chạy test)."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

#: Chuỗi riêng của Giờ Xanh trộn vào khóa: chương trình khác trên cùng máy gọi DPAPI không có chuỗi này thì không giải mã được.
ENTROPY = b"GioXanh/OGK-Agent/v1"
CRYPTPROTECT_UI_FORBIDDEN = 0x1
CRYPTPROTECT_LOCAL_MACHINE = 0x4
AVAILABLE = sys.platform == "win32"


class _Blob(ctypes.Structure):
    _fields_ = (("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char)))


def _blob(data: bytes) -> tuple[_Blob, ctypes.Array]:
    buffer = ctypes.create_string_buffer(data, len(data))
    return _Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char))), buffer


def _call(function_name: str, data: bytes, flags: int) -> bytes:
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    source, _keep = _blob(data)
    entropy, _keep_entropy = _blob(ENTROPY)
    out = _Blob()
    ok = getattr(crypt32, function_name)(ctypes.byref(source), None, ctypes.byref(entropy), None, None, flags, ctypes.byref(out))
    if not ok:
        raise OSError(ctypes.get_last_error(), f"{function_name} thất bại")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        kernel32.LocalFree(out.pbData)


def protect(data: bytes) -> bytes:
    return _call("CryptProtectData", data, CRYPTPROTECT_UI_FORBIDDEN | CRYPTPROTECT_LOCAL_MACHINE)


def unprotect(blob: bytes) -> bytes:
    """Sai máy, sai chuỗi riêng, hay khối bị sửa thì Windows từ chối: OSError."""
    return _call("CryptUnprotectData", blob, CRYPTPROTECT_UI_FORBIDDEN)
