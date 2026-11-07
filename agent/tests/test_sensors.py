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
