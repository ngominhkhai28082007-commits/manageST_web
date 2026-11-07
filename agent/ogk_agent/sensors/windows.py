"""Cảm biến cho Windows, chỉ dùng thư viện chuẩn (ctypes), không cài thêm gì.

Lưu ý quan trọng cho bước làm Windows Service: dịch vụ chạy ở "session 0" không nhìn thấy cửa sổ của người dùng,
nên cảm biến này phải chạy trong phiên đăng nhập của trẻ (Tray UI) rồi báo về dịch vụ qua named pipe."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from . import Sample, app_name

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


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

    def sample(self) -> Sample:
        return Sample(self._foreground_app(), self._idle_seconds())

    def _foreground_app(self) -> str | None:
        window = self._user32.GetForegroundWindow()
        if not window:
            return None
        pid = wintypes.DWORD()
        self._user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
        handle = self._kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not handle:
            return None
        try:
            buffer = ctypes.create_unicode_buffer(1024)
            size = wintypes.DWORD(len(buffer))
            if not self._kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return None
            return app_name(buffer.value) or None
        finally:
            self._kernel32.CloseHandle(handle)

    def _idle_seconds(self) -> float:
        info = _LastInputInfo(ctypes.sizeof(_LastInputInfo), 0)
        if not self._user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        # Cả hai đều là bộ đếm 32 bit tính bằng mili giây (quay vòng sau ~49 ngày), nên trừ rồi cắt về 32 bit.
        return ((self._kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF) / 1000
