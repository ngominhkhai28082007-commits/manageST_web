"""Mã hóa trường nhạy cảm khi lưu (đề F5.5): AES-256-GCM, khóa từ biến môi trường, đọc ra trong suốt cho mã ứng dụng."""

from __future__ import annotations

import base64
import os

import pytest
from cryptography.exceptions import InvalidTag
from fastapi.testclient import TestClient
from sqlalchemy import text

from ogk_server import field_crypto
from ogk_server.clock import Clock
from ogk_server.db import make_engine
from ogk_server.main import create_app

from .conftest import make_settings
from .helpers import enroll, register


def raw_rows(engine, sql: str) -> list[tuple]:  # noqa: ANN001
    with engine.connect() as conn:
        return [tuple(r) for r in conn.execute(text(sql))]


@pytest.fixture
def stack(tmp_path, clock):  # noqa: ANN001, ANN201
    settings = make_settings(database_url=f"sqlite:///{tmp_path / 'ogk.db'}")
    engine = make_engine(settings.database_url)
    app = create_app(settings, Clock(settings.timezone, now_fn=lambda: clock.now), engine)
    with TestClient(app) as client:
        yield client, engine


def test_the_database_file_holds_no_phone_number_or_child_name_in_clear(stack) -> None:  # noqa: ANN001
    client, engine = stack
    enroll(client, register(client), child_name="Bé An", device_name="Máy tính của An")
    stored = raw_rows(engine, "SELECT phone, display_name FROM accounts") + raw_rows(engine, "SELECT name FROM children")
    stored += raw_rows(engine, "SELECT name FROM devices")
    flat = " ".join(str(v) for row in stored for v in row)
    assert "0912345678" not in flat and "Bé An" not in flat and "của An" not in flat
    assert all(str(v).startswith("enc1:") for row in stored for v in row)
    # ... nhưng mã ứng dụng vẫn đọc ra chữ thường, và đăng nhập bằng số điện thoại vẫn chạy (mã hóa tất định).
    assert client.post("/auth/login", json={"id": "0912 345 678", "password": "matkhau123"}).status_code == 200
    assert client.get("/children", headers=register_login(client)).json()[0]["name"] == "Bé An"


def register_login(client) -> dict:  # noqa: ANN001
    token = client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_a_lookup_field_gives_the_same_ciphertext_and_a_name_never_does() -> None:
    field_crypto.configure("test-secret-key-test-secret-key-0123456789")
    phone = field_crypto.encrypt("0912345678", "accounts.phone", deterministic=True)
    assert phone == field_crypto.encrypt("0912345678", "accounts.phone", deterministic=True)  # để WHERE phone = ? và UNIQUE chạy
    assert field_crypto.encrypt("Bé An", "children.name", deterministic=False) != field_crypto.encrypt("Bé An", "children.name", deterministic=False)
    assert field_crypto.decrypt(phone, "accounts.phone") == "0912345678"


def test_a_ciphertext_moved_to_another_column_or_read_with_another_key_does_not_open() -> None:
    field_crypto.configure("test-secret-key-test-secret-key-0123456789")
    name = field_crypto.encrypt("Bé An", "children.name", deterministic=False)
    with pytest.raises(InvalidTag):
        field_crypto.decrypt(name, "accounts.display_name")  # mục đích của cột là dữ liệu kèm (AAD)
    field_crypto.configure("another-secret-another-secret-0123456789")
    with pytest.raises(InvalidTag):
        field_crypto.decrypt(name, "children.name")
    field_crypto.configure("test-secret-key-test-secret-key-0123456789")


def test_a_separate_data_key_can_be_set_and_must_be_32_bytes() -> None:
    field_crypto.configure("x", base64.b64encode(os.urandom(32)).decode())
    assert field_crypto.decrypt(field_crypto.encrypt("a", "p", deterministic=False), "p") == "a"
    with pytest.raises(ValueError, match="32 byte"):
        field_crypto.configure("x", base64.b64encode(b"short").decode())
    field_crypto.configure("test-secret-key-test-secret-key-0123456789")


def test_values_saved_before_encryption_are_encrypted_at_startup(tmp_path, clock) -> None:  # noqa: ANN001
    settings = make_settings(database_url=f"sqlite:///{tmp_path / 'old.db'}")
    engine = make_engine(settings.database_url)
    with TestClient(create_app(settings, Clock(settings.timezone, now_fn=lambda: clock.now), engine)) as client:
        register(client)
    with engine.begin() as conn:  # giả làm cơ sở dữ liệu cũ: chữ thường
        conn.execute(text("UPDATE accounts SET phone = '0912345678', display_name = 'Mẹ An'"))
    with TestClient(create_app(settings, Clock(settings.timezone, now_fn=lambda: clock.now), engine)) as client:
        assert all(str(v).startswith("enc1:") for row in raw_rows(engine, "SELECT phone, display_name FROM accounts") for v in row)
        assert client.post("/auth/login", json={"id": "0912345678", "password": "matkhau123"}).status_code == 200
