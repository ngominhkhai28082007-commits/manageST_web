"""Quyền thư mục dữ liệu của agent trên Windows (đề F5.7, lát 4): chỉ SYSTEM và Administrators được ghi.

Dùng `icacls` có sẵn trong Windows (không cài thêm gì) và ghi nhóm bằng SID, vì tên nhóm đổi theo ngôn ngữ của Windows:
S-1-5-18 là SYSTEM, S-1-5-32-544 là Administrators, S-1-5-32-545 là Users (mọi tài khoản thường, gồm tài khoản của trẻ)."""

from __future__ import annotations

import ctypes
import os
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


# ---- tài khoản của trẻ không được là quản trị viên (đề F5.7) ----------------------------------------------------------

ADMINS_SID = "S-1-5-32-544"
#: Tên nhóm Administrators đổi theo ngôn ngữ Windows: tra từ SID rồi hỏi danh sách thành viên qua ADSI. Không cần quyền quản trị.
_LIST_ADMINS = (
    r"$g = (New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544'))"
    r".Translate([System.Security.Principal.NTAccount]).Value.Split('\')[-1];"
    r"([ADSI]('WinNT://./' + $g + ',group')).psbase.Invoke('Members') | "
    r"ForEach-Object { $_.GetType().InvokeMember('Name', 'GetProperty', $null, $_, $null) }"
)


def administrators() -> list[str]:
    """Tên các tài khoản (và nhóm) đang thuộc nhóm Administrators của máy này."""
    result = subprocess.run(["powershell", "-NoProfile", "-Command", _LIST_ADMINS], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise OSError(f"Không đọc được nhóm Administrators: {result.stderr.strip()}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def is_administrator(account: str, admins: list[str]) -> bool:
    r"""Tên dạng "MAY\An" hay chỉ "an" đều so với tên trong nhóm, không phân biệt hoa thường."""
    name = account.split("\\")[-1].casefold()
    return any(member.split("\\")[-1].casefold() == name for member in admins)


def current_account_is_administrator() -> bool:
    """Tài khoản đang chạy có thuộc Administrators không, kể cả khi UAC đang lọc quyền ("Group used for deny only").
    IsUserAnAdmin thì trả False trong trường hợp đó, nên phải đọc danh sách nhóm của chính phiên đăng nhập."""
    whoami = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "whoami.exe"
    result = subprocess.run([str(whoami), "/groups", "/fo", "csv"], capture_output=True, text=True, check=False)
    return ADMINS_SID in result.stdout
