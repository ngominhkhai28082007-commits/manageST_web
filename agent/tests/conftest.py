from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from ogk_agent.clock import Clock
from ogk_agent.store import LocalStore

#: Thứ Năm 22/10/2026, 20:30 giờ Việt Nam (UTC+7), cùng mốc với test của server.
START = datetime(2026, 10, 22, 13, 30, tzinfo=timezone.utc)


class FakeNow:
    """Đồng hồ giả: test chủ động tua giờ. `now` là giờ trên máy, `steady` là đồng hồ đơn điệu (giây)."""

    def __init__(self) -> None:
        self.now = START
        self.steady = 0.0

    def advance(self, **kwargs: float) -> None:
        """Thời gian thật trôi qua: cả giờ máy lẫn đồng hồ đơn điệu cùng đi."""
        step = timedelta(**kwargs)
        self.now += step
        self.steady += step.total_seconds()

    def set_system_clock(self, **kwargs: float) -> None:
        """Có người đổi giờ máy: chỉ giờ máy nhảy, đồng hồ đơn điệu đứng yên."""
        self.now += timedelta(**kwargs)


@pytest.fixture
def now() -> FakeNow:
    return FakeNow()


@pytest.fixture
def clock(now: FakeNow) -> Clock:
    return Clock("Asia/Ho_Chi_Minh", now_fn=lambda: now.now)


@pytest.fixture
def store() -> LocalStore:
    s = LocalStore(":memory:")
    yield s
    s.close()
