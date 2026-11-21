"""Chặn thật (lát 3, đề F2.2): đóng êm trước, quá 5 giây mới đóng hẳn; không bao giờ đóng thứ trong danh sách bảo vệ."""

from __future__ import annotations

import subprocess
import sys
import time

import pytest

from ogk_agent.enforce_windows import CLOSE_GRACE_SECONDS, PROTECTED, WindowsActions
from ogk_agent.policy import Decision

BLOCK_APP = Decision("block", "app", "Bố mẹ đã chặn ứng dụng này.", 60)
BLOCK_DEVICE = Decision("block", "device", "Bạn đã dùng hết giờ hôm nay.", 0)
ALLOW = Decision("allow", None, "", 60)


class FakeProcesses:
    def __init__(self, running: dict[str, list[int]]) -> None:
        self.running = running
        self.closed: list[list[int]] = []
        self.killed: list[list[int]] = []

    def find(self, app: str) -> list[int]:
        return list(self.running.get(app, []))

    def close_windows(self, pids) -> None:  # noqa: ANN001
        self.closed.append(list(pids))

    def terminate(self, pids) -> None:  # noqa: ANN001
        self.killed.append(list(pids))
        for app, alive in self.running.items():
            self.running[app] = [p for p in alive if p not in pids]


class Steady:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_a_blocked_app_is_asked_to_close_first_and_only_ended_after_the_grace() -> None:
    processes, steady = FakeProcesses({"game": [11, 12]}), Steady()
    actions = WindowsActions(processes, steady)
    actions.apply(BLOCK_APP, "game")
    assert processes.closed == [[11, 12]] and processes.killed == []  # như trẻ tự bấm X: kịp lưu bài
    steady.now = CLOSE_GRACE_SECONDS - 1
    actions.apply(BLOCK_APP, "game")
    assert processes.killed == []
    steady.now = CLOSE_GRACE_SECONDS + 0.1
    actions.apply(BLOCK_APP, "game")
    assert processes.killed == [[11, 12]]


def test_an_app_that_closes_by_itself_is_never_killed() -> None:
    processes, steady = FakeProcesses({"game": [11]}), Steady()
    actions = WindowsActions(processes, steady)
    actions.apply(BLOCK_APP, "game")
    processes.running["game"] = []  # trẻ lưu bài rồi tự đóng
    steady.now = 60
    actions.apply(BLOCK_APP, "game")
    assert processes.killed == []


def test_protected_programs_and_device_locks_never_close_anything() -> None:
    processes = FakeProcesses({name: [1] for name in ("explorer", "taskmgr", "python", "không rõ", "chrome")})
    actions = WindowsActions(processes, Steady())
    for name in ("explorer", "taskmgr", "python", "không rõ"):
        assert name in PROTECTED
        actions.apply(BLOCK_APP, name)
    actions.apply(BLOCK_DEVICE, "chrome")  # khóa cả máy là việc của B2, không đóng ứng dụng đang mở
    actions.apply(ALLOW, "chrome")
    assert processes.closed == [] and processes.killed == []


def test_coming_back_later_starts_a_new_grace() -> None:
    processes, steady = FakeProcesses({"game": [11]}), Steady()
    actions = WindowsActions(processes, steady)
    actions.apply(BLOCK_APP, "game")
    actions.apply(ALLOW, "chrome")  # trẻ chuyển sang ứng dụng khác
    steady.now = 100
    actions.apply(BLOCK_APP, "game")  # mở lại trò chơi: lại được đóng êm trước
    assert processes.killed == [] and len(processes.closed) == 2
    actions.release()
    steady.now = 200
    actions.apply(BLOCK_APP, "game")
    assert processes.killed == []


@pytest.mark.skipif(sys.platform != "win32", reason="Chỉ chạy trên Windows")
def test_the_real_win32_calls_find_and_end_a_process_in_this_session() -> None:
    from ogk_agent.enforce_windows import Win32Processes

    # Một tiến trình vô hại, không có cửa sổ: "ping" chạy 30 giây.
    child = subprocess.Popen(["ping", "-n", "30", "127.0.0.1"], stdout=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        processes = Win32Processes()
        assert child.pid in processes.find("ping")
        processes.close_windows([child.pid])  # không có cửa sổ nên không có gì xảy ra
        assert child.poll() is None
        processes.terminate([child.pid])
        deadline = time.monotonic() + 5
        while child.poll() is None and time.monotonic() < deadline:
            time.sleep(0.05)
        assert child.poll() is not None
        assert child.pid not in processes.find("ping")
    finally:
        if child.poll() is None:
            child.kill()
