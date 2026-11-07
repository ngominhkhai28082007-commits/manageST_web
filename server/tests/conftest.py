from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from ogk_server.clock import Clock
from ogk_server.config import Settings
from ogk_server.db import make_engine
from ogk_server.main import create_app

#: Thứ Năm 22/10/2026, 20:30 giờ Việt Nam (UTC+7): cùng mốc "bây giờ" của bản thử trên giao diện.
START = datetime(2026, 10, 22, 13, 30, tzinfo=timezone.utc)


class TestClock:
    """Đồng hồ giả: test chủ động tua giờ để thử hết hạn mã, dọn dữ liệu quá 90 ngày..."""

    __test__ = False

    def __init__(self) -> None:
        self.now = START

    def advance(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock() -> TestClock:
    return TestClock()


def make_settings(**overrides) -> Settings:  # noqa: ANN003
    base = {
        "database_url": "sqlite:///:memory:",
        "secret_key": "test-secret-key-test-secret-key-0123456789",
        "dev_mode": True,
        "run_background_jobs": False,
        "rate_limit_per_minute": 0,
    }
    base.update(overrides)
    return Settings(**base)


@pytest.fixture
def app(clock: TestClock):  # noqa: ANN201
    settings = make_settings()
    engine = make_engine(settings.database_url)
    return create_app(settings, Clock(settings.timezone, now_fn=lambda: clock.now), engine)


@pytest.fixture
def client(app):  # noqa: ANN001, ANN201
    with TestClient(app) as c:
        yield c
