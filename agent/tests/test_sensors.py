from __future__ import annotations

import sys

import pytest

from ogk_agent.sensors import app_name


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (r"C:\Program Files\Google\Chrome\Application\chrome.exe", "chrome"),
        (r"C:\Windows\System32\NOTEPAD.EXE", "notepad"),
        (r"D:\Games\Some Game\Game.Launcher.exe", "game.launcher"),
        ("chrome.exe", "chrome"),
        ("", ""),
    ],
)
def test_app_name_is_the_lowercase_program_name(path: str, expected: str) -> None:
    assert app_name(path) == expected


@pytest.mark.skipif(sys.platform != "win32", reason="Cảm biến này chỉ chạy trên Windows")
def test_windows_sensor_reads_this_machine() -> None:
    from ogk_agent.sensors.windows import WindowsSensor

    sample = WindowsSensor().sample()
    assert sample.idle_seconds >= 0
    assert sample.app is None or (sample.app == sample.app.lower() and not sample.app.endswith(".exe") and sample.app)
    assert sample.locked is False  # máy chạy test đang mở khóa


class FakeUser32:
    """Chỉ giả ba hàm dò bàn làm việc đang nhận bàn phím và chuột."""

    def __init__(self, desktop: str | None) -> None:
        self.desktop = desktop
        self.closed = False

    def OpenInputDesktop(self, flags: int, inherit: bool, access: int) -> int:  # noqa: N802 - tên hàm Win32
        return 0 if self.desktop is None else 42

    def GetUserObjectInformationW(self, handle: int, index: int, buffer, size: int, needed) -> bool:  # noqa: ANN001, N802
        buffer.value = self.desktop
        return True

    def CloseDesktop(self, handle: int) -> bool:  # noqa: N802
        self.closed = True
        return True


@pytest.mark.skipif(sys.platform != "win32", reason="Cảm biến này chỉ chạy trên Windows")
@pytest.mark.parametrize(("desktop", "locked"), [("Default", False), ("Winlogon", True), ("Screen-saver", True), (None, True)])
def test_the_machine_counts_as_locked_when_input_is_not_on_the_default_desktop(desktop: str | None, locked: bool) -> None:
    from ogk_agent.sensors.windows import WindowsSensor

    sensor = WindowsSensor()
    fake = FakeUser32(desktop)
    sensor._user32 = fake
    assert sensor.input_desktop_is_locked() is locked
    assert fake.closed is (desktop is not None)  # mở được thì phải đóng lại


@pytest.mark.skipif(sys.platform != "win32", reason="Cảm biến này chỉ chạy trên Windows")
def test_the_lock_screen_app_in_front_also_means_locked(monkeypatch: pytest.MonkeyPatch) -> None:
    from ogk_agent.sensors.windows import WindowsSensor

    sensor = WindowsSensor()
    monkeypatch.setattr(sensor, "_foreground", lambda: (r"C:\Windows\SystemApps\Microsoft.LockApp_cw5n1h2txyewy\LockApp.exe", 4242))
    monkeypatch.setattr(sensor, "input_desktop_is_locked", lambda: False)
    assert sensor.sample().locked is True
