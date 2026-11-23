"""Chạy agent thành Windows Service dưới SYSTEM (đề mục 4.1, lát 4), có Service Recovery tự khởi động lại khi bị tắt ngang.

Không thêm thư viện: nói chuyện với Service Control Manager (SCM) bằng ctypes. Dịch vụ chạy bằng trình Python gốc (không phải
python.exe của venv, vì đó chỉ là trình khởi chạy sinh ra tiến trình con, SCM sẽ không nhận ra), PYTHONPATH trỏ vào venv đặt
trong mục Environment của dịch vụ.

Minh bạch (Quy định 4): tên hiển thị nói rõ đây là Giờ Xanh; biểu tượng khay được đặt tự chạy khi đăng nhập để luôn hiện;
`uninstall-service` gỡ sạch dịch vụ, mục tự chạy và dữ liệu."""

from __future__ import annotations

import ctypes
import logging
import subprocess
import sys
import threading
from collections.abc import Callable, Sequence
from ctypes import wintypes
from pathlib import Path

log = logging.getLogger("ogk_agent")

SERVICE_NAME = "GioXanhAgent"
DISPLAY_NAME = "Giờ Xanh - đếm giờ dùng máy (trẻ đã đồng ý)"
DESCRIPTION = (
    "Giờ Xanh: quản lý thời gian dùng máy của trẻ, có sự đồng ý của trẻ. Biểu tượng đồng hồ luôn hiện ở khay; "
    "trẻ tự gỡ được bất cứ lúc nào từ biểu tượng đó."
)
SERVICE_KEY = rf"HKLM\SYSTEM\CurrentControlSet\Services\{SERVICE_NAME}"
RUN_KEY = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
TRAY_VALUE = "GioXanhTray"
#: Service Recovery: bị tắt ngang thì 5 giây sau chạy lại, lần thứ ba trở đi chờ 60 giây; quên đếm sau một ngày.
RECOVERY = ("reset=", "86400", "actions=", "restart/5000/restart/5000/restart/60000")

#: Chính sách trình duyệt tắt DNS-over-HTTPS (F2.6), chỉ đặt khi chặn thật. Trình duyệt hiện "do tổ chức quản lý": trẻ thấy được.
DOH_POLICIES = (
    (r"HKLM\SOFTWARE\Policies\Google\Chrome", "DnsOverHttpsMode", "REG_SZ", "off"),
    (r"HKLM\SOFTWARE\Policies\Microsoft\Edge", "DnsOverHttpsMode", "REG_SZ", "off"),
    (r"HKLM\SOFTWARE\Policies\BraveSoftware\Brave", "DnsOverHttpsMode", "REG_SZ", "off"),
    (r"HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS", "Enabled", "REG_DWORD", "0"),
    (r"HKLM\SOFTWARE\Policies\Mozilla\Firefox\DNSOverHTTPS", "Locked", "REG_DWORD", "1"),
)

#: Tường lửa (F2.7): chặn DNS đi thẳng ra ngoài (UDP/TCP 53) và DNS-over-TLS (TCP 853) cho **mọi tiến trình của người dùng đăng nhập**
#: (điều kiện LocalUser = nhóm Interactive Users, SDDL "IU"). Agent chạy dưới SYSTEM nên vẫn hỏi được máy DNS thượng nguồn; trình
#: duyệt và ứng dụng của trẻ chỉ còn đường qua DNS proxy. Không dùng "chặn tất cả trừ agent" vì luật chặn của Windows luôn thắng luật
#: cho phép. Tên luật có chữ "Gio Xanh" để ai mở Windows Defender Firewall cũng thấy (Quy định 4: không ẩn).
FIREWALL_RULES = (
    ("GioXanh-DNS-UDP", "UDP", "53", "Gio Xanh: chan DNS di thang (UDP 53), chi di qua DNS proxy cua agent"),
    ("GioXanh-DNS-TCP", "TCP", "53", "Gio Xanh: chan DNS di thang (TCP 53), chi di qua DNS proxy cua agent"),
    ("GioXanh-DoT", "TCP", "853", "Gio Xanh: chan DNS-over-TLS (TCP 853)"),
)
INTERACTIVE_USERS = "D:(A;;CC;;;IU)"


def firewall_add_commands() -> list[list[str]]:
    return [
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
         f"New-NetFirewallRule -Name '{name}' -DisplayName '{label}' -Direction Outbound -Action Block -Protocol {proto} "
         f"-RemotePort {port} -LocalUser '{INTERACTIVE_USERS}' -Profile Any | Out-Null"]
        for name, proto, port, label in FIREWALL_RULES
    ]


def firewall_remove_commands() -> list[list[str]]:
    return [["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", f"Remove-NetFirewallRule -Name '{name}'"] for name, *_ in FIREWALL_RULES]


Runner = Callable[[Sequence[str]], None]


def _run_command(args: Sequence[str]) -> None:
    result = subprocess.run(list(args), capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise OSError(f"{' '.join(args)}: {(result.stdout + result.stderr).strip()}")


def install_commands(python: str, pythonw: str, pythonpath: str, data_dir: Path, *, enforce: bool) -> list[list[str]]:
    """Các lệnh `sc` và `reg` để cài: tách riêng để kiểm được mà không cần quyền quản trị."""
    service_args = f'"{python}" -X utf8 -m ogk_agent --data-dir "{data_dir}" service' + (" --enforce" if enforce else "")
    tray = f'"{pythonw}" -m ogk_agent tray'
    return [
        ["sc.exe", "create", SERVICE_NAME, "binPath=", service_args, "start=", "auto", "obj=", "LocalSystem", "DisplayName=", DISPLAY_NAME],
        ["sc.exe", "description", SERVICE_NAME, DESCRIPTION],
        ["reg", "add", SERVICE_KEY, "/v", "Environment", "/t", "REG_MULTI_SZ", "/d", f"PYTHONPATH={pythonpath}", "/f"],
        ["sc.exe", "failure", SERVICE_NAME, *RECOVERY],
        # Biểu tượng khay tự chạy cho mọi tài khoản khi đăng nhập: dịch vụ chạy thì trẻ luôn thấy nó (Quy định 4, F5.9).
        ["reg", "add", RUN_KEY, "/v", TRAY_VALUE, "/t", "REG_SZ", "/d", tray, "/f"],
        *([["reg", "add", key, "/v", name, "/t", kind, "/d", value, "/f"] for key, name, kind, value in DOH_POLICIES] if enforce else []),
        *(firewall_remove_commands_if_any() + firewall_add_commands() if enforce else []),
        ["sc.exe", "start", SERVICE_NAME],
    ]


def firewall_remove_commands_if_any() -> list[list[str]]:
    """Cài lại lần hai không tạo luật trùng tên (New-NetFirewallRule báo lỗi khi tên đã có): gỡ trước, bỏ qua nếu chưa có.
    `; exit 0` vì PowerShell vẫn trả mã 1 khi luật chưa có dù đã SilentlyContinue, và trình cài sẽ tưởng là thất bại."""
    return [[*cmd[:-1], cmd[-1] + " -ErrorAction SilentlyContinue; exit 0"] for cmd in firewall_remove_commands()]


def doh_policy_removals() -> list[list[str]]:
    """Gỡ đúng các giá trị Giờ Xanh đã đặt (không xóa cả khóa chính sách của trình duyệt)."""
    return [["reg", "delete", key, "/v", name, "/f"] for key, name, _kind, _value in DOH_POLICIES]


def uninstall_commands() -> list[list[str]]:
    return [
        ["sc.exe", "stop", SERVICE_NAME],
        ["sc.exe", "delete", SERVICE_NAME],
        ["reg", "delete", RUN_KEY, "/v", TRAY_VALUE, "/f"],
        *doh_policy_removals(),
        *firewall_remove_commands(),
    ]


def remove_self(run: Runner = _run_command) -> list[str]:
    """Dịch vụ tự gỡ mình khi trẻ bấm "Gỡ" (C4): đánh dấu xóa dịch vụ (đang chạy thì Windows xóa ngay khi nó dừng) và xóa mục tự chạy
    của Tray. Không gọi `sc stop`: dịch vụ đang tự dừng rồi. Trả về các lỗi bỏ qua được."""
    skipped = []
    for args in (["sc.exe", "delete", SERVICE_NAME], ["reg", "delete", RUN_KEY, "/v", TRAY_VALUE, "/f"], *doh_policy_removals(), *firewall_remove_commands()):
        try:
            run(args)
        except OSError as error:
            skipped.append(str(error))
    return skipped


def install(python: str, pythonw: str, pythonpath: str, data_dir: Path, *, enforce: bool, run: Runner = _run_command) -> None:
    for args in install_commands(python, pythonw, pythonpath, data_dir, enforce=enforce):
        run(args)


def uninstall(run: Runner = _run_command) -> list[str]:
    """Gỡ hết, kể cả khi một phần đã gỡ trước đó (dịch vụ đã dừng, mục tự chạy đã xóa): trả về các lỗi bỏ qua được."""
    skipped = []
    for args in uninstall_commands():
        try:
            run(args)
        except OSError as error:
            skipped.append(str(error))
    return skipped


# ---- nói chuyện với Service Control Manager -------------------------------------------------------------------------

SERVICE_WIN32_OWN_PROCESS = 0x10
SERVICE_STOPPED, SERVICE_START_PENDING, SERVICE_STOP_PENDING, SERVICE_RUNNING = 1, 2, 3, 4
SERVICE_ACCEPT_STOP, SERVICE_ACCEPT_SHUTDOWN = 0x1, 0x4
SERVICE_CONTROL_STOP, SERVICE_CONTROL_INTERROGATE, SERVICE_CONTROL_SHUTDOWN = 1, 4, 5
NO_ERROR, ERROR_CALL_NOT_IMPLEMENTED = 0, 120


class _ServiceStatus(ctypes.Structure):
    _fields_ = (
        ("dwServiceType", wintypes.DWORD), ("dwCurrentState", wintypes.DWORD), ("dwControlsAccepted", wintypes.DWORD),
        ("dwWin32ExitCode", wintypes.DWORD), ("dwServiceSpecificExitCode", wintypes.DWORD), ("dwCheckPoint", wintypes.DWORD),
        ("dwWaitHint", wintypes.DWORD),
    )


_MAIN = ctypes.WINFUNCTYPE(None, wintypes.DWORD, ctypes.POINTER(wintypes.LPWSTR))
_HANDLER = ctypes.WINFUNCTYPE(wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.LPVOID)


class _TableEntry(ctypes.Structure):
    _fields_ = (("lpServiceName", wintypes.LPWSTR), ("lpServiceProc", _MAIN))


class ServiceHost:
    """Một dịch vụ "tự sở hữu tiến trình". `body(stop_requested)` chạy agent; `stop_requested` là một threading.Event được bật khi SCM bảo dừng."""

    def __init__(self, body: Callable[[threading.Event], int]) -> None:
        self._body = body
        self._stop = threading.Event()
        self._advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        self._advapi.RegisterServiceCtrlHandlerExW.restype = wintypes.HANDLE
        self._advapi.SetServiceStatus.argtypes = (wintypes.HANDLE, ctypes.POINTER(_ServiceStatus))
        self._handle = None
        self._status = _ServiceStatus(SERVICE_WIN32_OWN_PROCESS, SERVICE_START_PENDING, 0, NO_ERROR, 0, 0, 30000)
        # Giữ tham chiếu tới hàm gọi lại: ctypes mà để nó bị dọn rác thì SCM gọi vào vùng nhớ đã mất.
        self._main_ref = _MAIN(self._service_main)
        self._handler_ref = _HANDLER(self._handler)

    def _report(self, state: int, exit_code: int = NO_ERROR) -> None:
        self._status.dwCurrentState = state
        self._status.dwControlsAccepted = 0 if state == SERVICE_START_PENDING else SERVICE_ACCEPT_STOP | SERVICE_ACCEPT_SHUTDOWN
        self._status.dwWin32ExitCode = exit_code
        self._status.dwCheckPoint += 1
        if self._handle:
            self._advapi.SetServiceStatus(self._handle, ctypes.byref(self._status))

    def _handler(self, control: int, _event: int, _data: int, _context: int) -> int:
        if control in (SERVICE_CONTROL_STOP, SERVICE_CONTROL_SHUTDOWN):
            self._report(SERVICE_STOP_PENDING)
            self._stop.set()
            return NO_ERROR
        if control == SERVICE_CONTROL_INTERROGATE:
            return NO_ERROR
        return ERROR_CALL_NOT_IMPLEMENTED

    def _service_main(self, _argc: int, _argv: object) -> None:
        self._handle = self._advapi.RegisterServiceCtrlHandlerExW(SERVICE_NAME, self._handler_ref, None)
        self._report(SERVICE_RUNNING)
        code = 1
        try:
            code = self._body(self._stop)
        except Exception:  # noqa: BLE001 - mọi lỗi phải thành mã thoát khác 0 để Service Recovery chạy lại
            log.exception("Dịch vụ dừng vì lỗi.")
        # Mã khác 0 (lỗi) thì Service Recovery khởi động lại; dừng bình thường (bị thu hồi, được gỡ) thì không.
        self._report(SERVICE_STOPPED, NO_ERROR if code == 0 else 1066)  # 1066: ERROR_SERVICE_SPECIFIC_ERROR

    def run(self) -> None:
        """Chặn cho tới khi dịch vụ dừng. Chỉ chạy được khi chính SCM khởi động tiến trình này."""
        table = (_TableEntry * 2)(_TableEntry(SERVICE_NAME, self._main_ref), _TableEntry(None, _MAIN()))
        if not self._advapi.StartServiceCtrlDispatcherW(table):
            raise OSError(ctypes.get_last_error(), "Không nối được với Service Control Manager (lệnh này chỉ để Windows gọi khi chạy dịch vụ).")


def interpreter_paths() -> tuple[str, str, str]:
    """(python gốc, pythonw của venv cho Tray, PYTHONPATH gồm site-packages của venv và thư mục agent)."""
    import site

    base = Path(sys._base_executable)  # noqa: SLF001 - trình Python gốc phía sau venv
    venv_pythonw = Path(sys.executable).with_name("pythonw.exe")
    agent_dir = Path(__file__).resolve().parents[1]
    paths = [*site.getsitepackages(), str(agent_dir)]
    return str(base), str(venv_pythonw), ";".join(dict.fromkeys(paths))
