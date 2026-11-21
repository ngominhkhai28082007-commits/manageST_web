"""Quyền thư mục dữ liệu của agent trên Windows (đề F5.7, lát 4): chỉ SYSTEM và Administrators được ghi.

Dùng `icacls` có sẵn trong Windows (không cài thêm gì) và ghi nhóm bằng SID, vì tên nhóm đổi theo ngôn ngữ của Windows:
S-1-5-18 là SYSTEM, S-1-5-32-544 là Administrators, S-1-5-32-545 là Users (mọi tài khoản thường, gồm tài khoản của trẻ)."""

from __future__ import annotations

import ctypes
import subprocess
import sys
from pathlib import Path

SYSTEM, ADMINS, USERS = "*S-1-5-18", "*S-1-5-32-544", "*S-1-5-32-545"


def _icacls(*args: str) -> None:
    result = subprocess.run(["icacls", *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise OSError(f"icacls {' '.join(args)} lỗi: {(result.stdout + result.stderr).strip()}")


def lock_down(folder: Path) -> None:
    """Bỏ quyền kế thừa; SYSTEM và Administrators toàn quyền (kế thừa xuống mọi tệp bên trong); Users chỉ được xem danh sách thư mục.
    Vì vậy agent.db (có token của máy) trẻ không đọc, không ghi được; trẻ xem dữ liệu của mình qua Tray, không qua tệp."""
    _icacls(str(folder), "/inheritance:r", "/grant:r", f"{SYSTEM}:(OI)(CI)F", f"{ADMINS}:(OI)(CI)F", f"{USERS}:(RX)")


def let_users_read(file: Path) -> None:
    """Tệp cổng nội bộ: Tray chạy dưới tài khoản của trẻ phải đọc được để biết cổng và mã bí mật cục bộ."""
    _icacls(str(file), "/grant", f"{USERS}:(R)")


def reset(folder: Path) -> None:
    """Trả thư mục về quyền kế thừa bình thường (dùng khi gỡ, và để test dọn dẹp)."""
    _icacls(str(folder), "/reset", "/T", "/C")


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False
