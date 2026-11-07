from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from ogk_agent.clock import Clock
from ogk_agent.store import LocalStore

#: Thứ Năm 22/10/2026, 20:30 giờ Việt Nam (UTC+7), cùng mốc với test của server.
START = datetime(2026, 10, 22, 13, 30, tzinfo=timezone.utc)


class FakeNow:
    """Đồng hồ giả: test chủ động tua giờ."""

    def __init__(self) -> None:
        self.now = START

    def advance(self, **kwargs: float) -> None:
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
