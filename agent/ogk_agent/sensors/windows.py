"""Cảm biến cho Windows, chỉ dùng thư viện chuẩn (ctypes), không cài thêm gì.

Lưu ý quan trọng cho bước làm Windows Service: dịch vụ chạy ở "session 0" không nhìn thấy cửa sổ của người dùng,
nên cảm biến này phải chạy trong phiên đăng nhập của trẻ (Tray UI) rồi báo về dịch vụ qua named pipe."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from . import LOCK_SCREEN_APPS, Sample, app_name

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
DESKTOP_READOBJECTS = 0x0001
UOI_NAME = 2


class _LastInputInfo(ctypes.Structure):
    _fields_ = (("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD))


class WindowsSensor:
    def __init__(self) -> None:
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        u, k = self._user32, self._kernel32
        u.GetForegroundWindow.restype = wintypes.HWND
        u.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
        u.GetWindowThreadProcessId.restype = wintypes.DWORD
        u.GetLastInputInfo.argtypes = (ctypes.POINTER(_LastInputInfo),)
        u.GetLastInputInfo.restype = wintypes.BOOL
        k.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        k.OpenProcess.restype = wintypes.HANDLE
        k.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))
        k.QueryFullProcessImageNameW.restype = wintypes.BOOL
        k.CloseHandle.argtypes = (wintypes.HANDLE,)
        k.GetTickCount.restype = wintypes.DWORD
        u.OpenInputDesktop.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        u.OpenInputDesktop.restype = wintypes.HANDLE
        u.GetUserObjectInformationW.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD))
        u.GetUserObjectInformationW.restype = wintypes.BOOL
        u.CloseDesktop.argtypes = (wintypes.HANDLE,)

    def sample(self) -> Sample:
        path, pid = self._foreground()
        app = (app_name(path) or None) if path else None
        return Sample(app, self._idle_seconds(), self.input_desktop_is_locked() or app in LOCK_SCREEN_APPS, path, pid)

    def image_path(self, pid: int) -> str | None:
        """Đường dẫn tệp chương trình của một tiến trình, hoặc None nếu không còn chạy hay không mở được."""
        handle = self._kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return None
        try:
            buffer = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buffer))
            if not self._kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return None
            return buffer.value or None
        finally:
            self._kernel32.CloseHandle(handle)

    def input_desktop_is_locked(self) -> bool:
        """Khi máy khóa, bàn phím và chuột chuyển sang bàn làm việc an toàn "Winlogon": tiến trình của trẻ không mở được nó,
        hoặc mở được nhưng tên không phải "Default". Không đọc gì trên màn hình, chỉ hỏi tên bàn làm việc."""
        desktop = self._user32.OpenInputDesktop(0, False, DESKTOP_READOBJECTS)
        if not desktop:
            return True
        try:
            name = ctypes.create_unicode_buffer(64)
            needed = wintypes.DWORD()
            if not self._user32.GetUserObjectInformationW(desktop, UOI_NAME, name, ctypes.sizeof(name), ctypes.byref(needed)):
                return False  # không đọc được tên: đừng đoán là khóa, kẻo bỏ sót giờ dùng thật
            return name.value.lower() != "default"
        finally:
            self._user32.CloseDesktop(desktop)

    def _foreground(self) -> tuple[str | None, int | None]:
        window = self._user32.GetForegroundWindow()
        if not window:
            return None, None
        pid = wintypes.DWORD()
        self._user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
        return self.image_path(pid.value), pid.value or None

    def _idle_seconds(self) -> float:
        info = _LastInputInfo(ctypes.sizeof(_LastInputInfo), 0)
        if not self._user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        # Cả hai đều là bộ đếm 32 bit tính bằng mili giây (quay vòng sau ~49 ngày), nên trừ rồi cắt về 32 bit.
        return ((self._kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000
