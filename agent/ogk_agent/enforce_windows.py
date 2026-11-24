"""Chặn thật trên Windows (lát 3). Chỉ dùng khi chạy `python -m ogk_agent run --enforce`; mặc định agent chỉ ghi nhật ký.

Ứng dụng bị chặn (đề F2.2): gửi WM_CLOSE để ứng dụng tự đóng êm (trẻ kịp lưu bài), quá `CLOSE_GRACE_SECONDS` vẫn chạy thì
TerminateProcess. Lý do bị chặn hiện ở cửa sổ của biểu tượng khay, không bao giờ đóng ứng dụng trong im lặng.

Khóa cả máy (đề F1.1, F1.2: hết giờ, giờ ngủ, "Khóa ngay"): LockWorkStation ngay khi có quyết định khóa. Trẻ mở khóa trong lúc vẫn
bị chặn thì có `RELOCK_SECONDS` để đọc lý do và xin thêm giờ ở cửa sổ Đồng hồ (Tray tự mở), rồi máy khóa lại. Khóa lại tức thì
nghe chặt hơn nhưng trẻ sẽ không bao giờ biết vì sao máy cứ tự khóa (Quy định 4: không chặn trong im lặng)."""

from __future__ import annotations

import ctypes
import logging
import os
import time
from collections.abc import Callable, Iterable
from ctypes import wintypes
from typing import Protocol

from .actions import LogOnlyActions
from .policy import Decision
from .sensors import UNKNOWN_APP, app_name

log = logging.getLogger("ogk_agent")

#: Gửi yêu cầu đóng êm rồi chờ chừng này giây mới đóng hẳn.
CLOSE_GRACE_SECONDS = 5.0
#: Trẻ mở khóa máy trong lúc vẫn bị chặn: chừng này giây để đọc lý do và xin thêm giờ, rồi khóa lại.
RELOCK_SECONDS = 20.0
#: Không bao giờ đóng, dù chính sách ghi gì: vỏ Windows, màn hình khóa, chính Giờ Xanh (chạy bằng Python), và những thứ trẻ cần để
#: tự gỡ app hay xem chuyện gì đang chạy (Quy định 4: chặn ứng dụng không được thành cách khóa trẻ khỏi quyền của mình).
PROTECTED = frozenset({
    UNKNOWN_APP, "system", "csrss", "winlogon", "wininit", "services", "lsass", "smss", "svchost", "dwm", "fontdrvhost",
    "explorer", "sihost", "ctfmon", "conhost", "lockapp", "logonui", "searchhost", "startmenuexperiencehost",
    "shellexperiencehost", "textinputhost", "applicationframehost", "taskmgr", "cmd", "powershell", "pwsh",
    "windowsterminal", "openconsole", "python", "pythonw", "py",
})


class Processes(Protocol):
    def find(self, app: str) -> list[int]: ...

    def close_windows(self, pids: Iterable[int]) -> None: ...

    def terminate(self, pids: Iterable[int]) -> None: ...


class Session(Protocol):
    def is_locked(self) -> bool: ...

    def lock(self) -> None: ...


class WindowsActions(LogOnlyActions):
    """Vẫn ghi nhật ký như `LogOnlyActions`, thêm việc đóng thật ứng dụng bị chặn và khóa thật cả máy."""

    enforcing = True

    def __init__(self, processes: Processes | None = None, steady: Callable[[], float] = time.monotonic, session: Session | None = None) -> None:
        super().__init__()
        self._processes = processes or Win32Processes()
        self._session = session or Win32Session()
        self._steady = steady
        #: Ứng dụng đang bị đóng -> lúc bắt đầu đóng êm.
        self._closing: dict[str, float] = {}
        #: Đã khóa máy ít nhất một lần cho đợt chặn này; lúc thấy trẻ vừa mở khóa (để đếm `RELOCK_SECONDS`).
        self._locked_once = False
        self._unlocked_at: float | None = None

    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None:
        super().apply(decision, app)
        self._apply_device(decision)
        self._apply_app(decision, app, disguised)

    def _apply_device(self, decision: Decision) -> None:
        if decision.state != "block" or decision.scope != "device":
            self._locked_once, self._unlocked_at = False, None  # hết bị chặn: lần sau lại khóa ngay
            return
        if self._session.is_locked():
            self._locked_once, self._unlocked_at = True, None
            return
        now = self._steady()
        if not self._locked_once:
            log.warning("Khóa máy. Lý do: %s", decision.reason)
            self._session.lock()
            self._locked_once = True
        elif self._unlocked_at is None:
            self._unlocked_at = now  # trẻ vừa mở khóa: cho thời gian đọc lý do ở cửa sổ Đồng hồ
        elif now - self._unlocked_at >= RELOCK_SECONDS:
            log.warning("Khóa lại máy sau %.0f giây vì vẫn đang bị chặn. Lý do: %s", RELOCK_SECONDS, decision.reason)
            self._session.lock()
            self._unlocked_at = None

    def _apply_app(self, decision: Decision, app: str | None, disguised: bool) -> None:
        # Tệp ngụy trang (vd trò chơi đổi tên thành explorer.exe) không được núp sau danh sách bảo vệ, vốn so theo tên tệp.
        if decision.state != "block" or decision.scope != "app" or not app or (app in PROTECTED and not disguised):
            self._closing.clear()  # không còn ứng dụng nào đang bị chặn ở trước mặt trẻ
            return
        pids = self._processes.find(app)
        if not pids:
            self._closing.pop(app, None)
            return
        started = self._closing.setdefault(app, self._steady())
        if self._steady() - started < CLOSE_GRACE_SECONDS:
            self._processes.close_windows(pids)
        else:
            log.warning("Đóng hẳn %s (%d tiến trình) vì không tự đóng sau %.0f giây. Lý do: %s", app, len(pids), CLOSE_GRACE_SECONDS, decision.reason)
            self._processes.terminate(pids)
            self._closing.pop(app, None)

    def release(self) -> None:
        """Máy ngừng được quản lý hoặc agent tự dừng: thôi đóng và thôi khóa lại. Không mở khóa hộ trẻ được (Windows chỉ mở bằng mật khẩu),
        nhưng lần trẻ mở khóa sau sẽ không bị khóa lại nữa."""
        super().release()
        self._closing.clear()
        self._locked_once, self._unlocked_at = False, None


# ---- Win32 -------------------------------------------------------------------------------------------------------

TH32CS_SNAPPROCESS = 0x00000002
PROCESS_TERMINATE = 0x0001
WM_CLOSE = 0x0010
INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value


class _ProcessEntry(ctypes.Structure):
    _fields_ = (
        ("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    )


class Win32Processes:
    """Tìm, đóng êm và đóng hẳn tiến trình bằng Win32 API qua ctypes. Chỉ đụng tới tiến trình trong cùng phiên đăng nhập."""

    def __init__(self) -> None:
        self._k = ctypes.WinDLL("kernel32", use_last_error=True)
        self._u = ctypes.WinDLL("user32", use_last_error=True)
        k, u = self._k, self._u
        k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(_ProcessEntry))
        k.Process32FirstW.restype = k.Process32NextW.restype = wintypes.BOOL
        k.ProcessIdToSessionId.argtypes = (wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
        k.ProcessIdToSessionId.restype = wintypes.BOOL
        k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k.OpenProcess.restype = wintypes.HANDLE
        k.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
        k.TerminateProcess.restype = wintypes.BOOL
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        self._enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        u.EnumWindows.argtypes = (self._enum_proc, wintypes.LPARAM)
        u.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.IsWindowVisible.argtypes = (wintypes.HWND,)
        u.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        self._own = {os.getpid(), os.getppid()}
        self._session = self._session_of(os.getpid())

    def _session_of(self, pid: int) -> int | None:
        session = wintypes.DWORD()
        return session.value if self._k.ProcessIdToSessionId(pid, ctypes.byref(session)) else None

    def find(self, app: str) -> list[int]:
        snapshot = self._k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if snapshot == INVALID_HANDLE_VALUE:
            return []
        found: list[int] = []
        try:
            entry = _ProcessEntry()
            entry.dwSize = ctypes.sizeof(_ProcessEntry)
            more = self._k.Process32FirstW(snapshot, ctypes.byref(entry))
            while more:
                pid = entry.th32ProcessID
                if app_name(entry.szExeFile) == app and pid not in self._own and self._session_of(pid) == self._session:
                    found.append(pid)
                more = self._k.Process32NextW(snapshot, ctypes.byref(entry))
        finally:
            self._k.CloseHandle(snapshot)
        return found

    def close_windows(self, pids: Iterable[int]) -> None:
        """Gửi WM_CLOSE tới các cửa sổ đang hiện của các tiến trình này, như khi trẻ tự bấm nút X (ứng dụng có thể hỏi lưu bài)."""
        wanted = set(pids)

        def visit(hwnd: int, _lparam: int) -> bool:
            pid = wintypes.DWORD()
            self._u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value in wanted and self._u.IsWindowVisible(hwnd):
                self._u.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            return True

        self._u.EnumWindows(self._enum_proc(visit), 0)

    def terminate(self, pids: Iterable[int]) -> None:
        for pid in pids:
            handle = self._k.OpenProcess(PROCESS_TERMINATE, False, pid)
            if not handle:
                continue  # đã tự thoát, hoặc không đủ quyền: bỏ qua
            try:
                self._k.TerminateProcess(handle, 1)
            finally:
                self._k.CloseHandle(handle)


class Win32Session:
    """Khóa phiên đăng nhập (như bấm Win+L) và hỏi phiên có đang khóa không. Phải chạy trong phiên của trẻ, không chạy được ở dịch vụ session 0."""

    def __init__(self) -> None:
        from .sensors.windows import WindowsSensor

        self._sensor = WindowsSensor()
        self._u = ctypes.WinDLL("user32", use_last_error=True)
        self._u.LockWorkStation.restype = wintypes.BOOL

    def is_locked(self) -> bool:
        return self._sensor.input_desktop_is_locked()

    def lock(self) -> None:
        if not self._u.LockWorkStation():
            log.warning("Không khóa được máy (lỗi Windows %d).", ctypes.get_last_error())
