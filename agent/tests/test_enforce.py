"""Chặn thật (lát 3, đề F2.2): đóng êm trước, quá 5 giây mới đóng hẳn; không bao giờ đóng thứ trong danh sách bảo vệ."""

from __future__ import annotations

import subprocess
import sys
import time

import pytest

from ogk_agent.enforce_windows import CLOSE_GRACE_SECONDS, PROTECTED, RELOCK_SECONDS, WindowsActions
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


class FakeSession:
    """Không bao giờ khóa máy thật trong test."""

    def __init__(self) -> None:
        self.locked = False
        self.locks = 0

    def is_locked(self) -> bool:
        return self.locked

    def lock(self) -> None:
        self.locks += 1
        self.locked = True


class Steady:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_a_blocked_app_is_asked_to_close_first_and_only_ended_after_the_grace() -> None:
    processes, steady = FakeProcesses({"game": [11, 12]}), Steady()
    actions = WindowsActions(processes, steady, FakeSession())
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
    actions = WindowsActions(processes, steady, FakeSession())
    actions.apply(BLOCK_APP, "game")
    processes.running["game"] = []  # trẻ lưu bài rồi tự đóng
    steady.now = 60
    actions.apply(BLOCK_APP, "game")
    assert processes.killed == []


def test_protected_programs_and_device_locks_never_close_anything() -> None:
    processes = FakeProcesses({name: [1] for name in ("explorer", "taskmgr", "python", "không rõ", "chrome")})
    actions = WindowsActions(processes, Steady(), FakeSession())
    for name in ("explorer", "taskmgr", "python", "không rõ"):
        assert name in PROTECTED
        actions.apply(BLOCK_APP, name)
    actions.apply(BLOCK_DEVICE, "chrome")  # khóa cả máy là việc của B2, không đóng ứng dụng đang mở
    actions.apply(ALLOW, "chrome")
    assert processes.closed == [] and processes.killed == []


def test_coming_back_later_starts_a_new_grace() -> None:
    processes, steady = FakeProcesses({"game": [11]}), Steady()
    actions = WindowsActions(processes, steady, FakeSession())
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


# ---- khóa cả máy (B2, đề F1.1 và F1.2) ------------------------------------------------------------------------------


def _locking() -> tuple[WindowsActions, FakeSession, Steady]:
    session, steady = FakeSession(), Steady()
    return WindowsActions(FakeProcesses({}), steady, session), session, steady


def test_a_device_block_locks_the_machine_at_once() -> None:
    actions, session, _ = _locking()
    actions.apply(BLOCK_DEVICE, "chrome")
    assert session.locks == 1
    actions.apply(BLOCK_DEVICE, None)  # đang khóa: không khóa chồng
    assert session.locks == 1


def test_unlocking_while_still_blocked_gives_time_to_read_why_then_locks_again() -> None:
    actions, session, steady = _locking()
    actions.apply(BLOCK_DEVICE, "chrome")
    session.locked = False  # trẻ nhập mật khẩu mở khóa
    steady.now = 100
    actions.apply(BLOCK_DEVICE, "chrome")
    steady.now = 100 + RELOCK_SECONDS - 1
    actions.apply(BLOCK_DEVICE, "chrome")
    assert session.locks == 1  # còn đang đọc lý do ở cửa sổ Đồng hồ
    steady.now = 100 + RELOCK_SECONDS
    actions.apply(BLOCK_DEVICE, "chrome")
    assert session.locks == 2


def test_once_the_block_is_over_the_machine_is_left_alone_and_the_next_block_locks_at_once() -> None:
    actions, session, steady = _locking()
    actions.apply(BLOCK_DEVICE, "chrome")
    session.locked = False
    actions.apply(ALLOW, "chrome")  # bố mẹ cho thêm giờ
    steady.now = 500
    actions.apply(ALLOW, "chrome")
    assert session.locks == 1
    actions.apply(BLOCK_DEVICE, "chrome")
    assert session.locks == 2


def test_release_stops_relocking() -> None:
    actions, session, steady = _locking()
    actions.apply(BLOCK_DEVICE, "chrome")
    session.locked = False
    actions.release()  # agent tự dừng hoặc máy ngừng được quản lý
    steady.now = 500
    actions.apply(ALLOW, "chrome")
    assert session.locks == 1


def test_a_disguised_game_cannot_hide_behind_the_protected_list() -> None:
    """Trò chơi đổi tên thành explorer.exe: mã băm cho biết đó là trò chơi, nên danh sách bảo vệ (so theo tên) không che được."""
    processes, steady = FakeProcesses({"explorer": [7]}), Steady()
    actions = WindowsActions(processes, steady, FakeSession())
    actions.apply(BLOCK_APP, "explorer")
    assert processes.closed == []  # Explorer thật: không bao giờ đóng
    actions.apply(BLOCK_APP, "explorer", disguised=True)
    assert processes.closed == [[7]]
