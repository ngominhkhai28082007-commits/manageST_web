from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ogk_server.clock import Clock
from ogk_server.db import make_engine
from ogk_server.main import create_app
from ogk_server.models import Account, UsageEvent
from ogk_server.seed import DEMO_PASSWORD, DEMO_USERNAME, check_allowed, seed_database

from .conftest import make_settings


def test_seed_refuses_to_run_without_dev_mode():
    with pytest.raises(RuntimeError, match="OGK_DEV_MODE"):
        check_allowed(make_settings(dev_mode=False))
    check_allowed(make_settings(dev_mode=True))


def test_seed_creates_a_usable_demo_account_and_is_safe_to_repeat():
    settings = make_settings()
    engine = make_engine(settings.database_url)
    clock = Clock(settings.timezone)
    assert seed_database(engine, clock) is True
    assert seed_database(engine, clock) is False  # lần hai không tạo trùng
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Account)) == 1
        assert db.scalar(select(func.count()).select_from(UsageEvent)) == 7 * 6

    with TestClient(create_app(settings, clock, engine)) as client:
        login = client.post("/auth/login", json={"id": DEMO_USERNAME, "password": DEMO_PASSWORD})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['token']}"}
        children = client.get("/children", headers=headers).json()
        assert [c["name"] for c in children] == ["Bé An"]
        report = client.get(f"/reports/{children[0]['id']}", headers=headers).json()
        assert report["used"] > 0 and len(report["topApps"]) == 3 and len(report["topDomains"]) == 3
