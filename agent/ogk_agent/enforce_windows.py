"""Chặn thật trên Windows (lát 3). Chỉ dùng khi chạy `python -m ogk_agent run --enforce`; mặc định agent chỉ ghi nhật ký.

Ứng dụng bị chặn (đề F2.2): gửi WM_CLOSE để ứng dụng tự đóng êm (trẻ kịp lưu bài), quá `CLOSE_GRACE_SECONDS` vẫn chạy thì
TerminateProcess. Lý do bị chặn hiện ở cửa sổ của biểu tượng khay, không bao giờ đóng ứng dụng trong im lặng.
Khóa cả máy (hết giờ, giờ ngủ, "Khóa ngay") là việc của lát 3 phần sau (B2): ở đây vẫn chỉ ghi nhật ký."""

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


class WindowsActions(LogOnlyActions):
    """Vẫn ghi nhật ký như `LogOnlyActions`, thêm việc đóng thật ứng dụng bị chặn."""

    def __init__(self, processes: Processes | None = None, steady: Callable[[], float] = time.monotonic) -> None:
        super().__init__()
        self._processes = processes or Win32Processes()
        self._steady = steady
        #: Ứng dụng đang bị đóng -> lúc bắt đầu đóng êm.
        self._closing: dict[str, float] = {}

    def apply(self, decision: Decision, app: str | None) -> None:
        super().apply(decision, app)
        if decision.state != "block" or decision.scope != "app" or not app or app in PROTECTED:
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
        super().release()
        self._closing.clear()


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
