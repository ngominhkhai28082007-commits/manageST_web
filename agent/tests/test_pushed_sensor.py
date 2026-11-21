"""Lát 4 (C1): Tray lấy mẫu trong phiên của trẻ và gửi cho agent, vì dịch vụ ở session 0 không nhìn thấy cửa sổ."""

from __future__ import annotations

from ogk_agent.sensors import Sample
from ogk_agent.sensors.pushed import FRESH_SECONDS, PushedSensor


class Steady:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_the_latest_fresh_sample_is_used_and_a_stale_one_counts_as_away() -> None:
    steady = Steady()
    sensor = PushedSensor(steady=steady)
    assert sensor.sample().app is None and sensor.sample().idle_seconds == float("inf")  # chưa có mẫu: không tính giờ
    sensor.push(Sample("chrome", 2))
    assert sensor.sample().app == "chrome"
    steady.now = FRESH_SECONDS + 1  # Tray treo hay đã tắt
    assert sensor.sample().app is None


def test_a_sample_whose_process_does_not_match_the_reported_program_is_dropped() -> None:
    running = {4242: r"C:\Games\game.exe"}
    sensor = PushedSensor(verify=running.get)
    assert sensor.push(Sample("game", 0, path=r"C:\GAMES\Game.exe", pid=4242))  # khác hoa thường vẫn là cùng tệp
    assert not sensor.push(Sample("hoctap", 0, path=r"C:\Hoc\hoctap.exe", pid=4242))  # khai là ứng dụng học nhưng tiến trình là trò chơi
    assert not sensor.push(Sample("hoctap", 0, path=r"C:\Hoc\hoctap.exe", pid=999))  # tiến trình không còn chạy
    assert sensor.sample().app == "game"
