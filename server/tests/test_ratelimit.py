"""Bộ đếm cửa sổ trượt: đếm đúng, và không giữ mãi những khóa đã hết lượt (máy chủ chạy nhiều tháng không phình bộ nhớ)."""

from __future__ import annotations

from ogk_server.ratelimit import SlidingWindow


class FakeTime:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_the_limit_and_frees_after_the_window() -> None:
    t = FakeTime()
    w = SlidingWindow(limit=2, window_seconds=60, clock=t)
    assert w.hit("a") and w.hit("a")
    assert not w.hit("a") and w.blocked("a")
    t.now = 61
    assert not w.blocked("a") and w.hit("a")


def test_asking_about_unknown_or_expired_keys_keeps_nothing() -> None:
    """Ai đó thử đăng nhập bằng hàng triệu tên lạ: mỗi tên không được để lại một mục trong bộ nhớ mãi mãi."""
    t = FakeTime()
    w = SlidingWindow(limit=5, window_seconds=60, clock=t)
    for i in range(1000):
        w.blocked(f"lạ-{i}")
    w.hit("cu")
    t.now = 61
    w.blocked("cu")
    assert w._hits == {}
