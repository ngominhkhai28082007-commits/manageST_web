"""Phiên phụ huynh (E4, đề F5.2): cookie HttpOnly + SameSite, chống CSRF mọi thao tác ghi, 12 giờ, đăng xuất hủy phiên phía máy chủ."""

from __future__ import annotations

from .conftest import make_settings
from .helpers import bearer, register

LOGIN = {"id": "an.me", "password": "matkhau123"}


def test_logging_in_sets_an_httponly_samesite_cookie_and_a_readable_csrf_cookie(client) -> None:  # noqa: ANN001
    register(client)
    reply = client.post("/auth/login", json=LOGIN)
    cookies = reply.headers.get_list("set-cookie")
    session = next(c for c in cookies if c.startswith("ogk_session="))
    csrf = next(c for c in cookies if c.startswith("ogk_csrf="))
    assert "HttpOnly" in session and "SameSite=lax" in session and "Max-Age=43200" in session  # 12 giờ
    assert "HttpOnly" not in csrf and reply.json()["csrfToken"] == csrf.split(";")[0].split("=", 1)[1]


def test_the_session_cookie_is_secure_when_running_for_real() -> None:
    assert make_settings(dev_mode=False).cookie_secure is True
    assert make_settings(dev_mode=True).cookie_secure is False  # http://localhost lúc phát triển


def test_a_write_through_the_cookie_needs_the_csrf_token(client) -> None:  # noqa: ANN001
    register(client)
    csrf = client.post("/auth/login", json=LOGIN).json()["csrfToken"]
    client.headers.pop("Authorization", None)  # chỉ dùng cookie, như trình duyệt
    body = {"childName": "Bé An", "birthYear": 2015, "deviceName": "Máy của An", "os": "Windows 11", "parentAgrees": True}
    assert client.get("/children").status_code == 200  # đọc không cần mã CSRF
    forged = client.post("/enroll/start", json=body)  # trang lạ khiến trình duyệt gửi kèm cookie, nhưng không biết mã
    assert forged.status_code == 403 and "CSRF" in forged.json()["detail"]
    assert client.post("/enroll/start", json=body, headers={"X-CSRF-Token": "doan-bua"}).status_code == 403
    assert client.post("/enroll/start", json=body, headers={"X-CSRF-Token": csrf}).status_code == 201


def test_logging_out_kills_the_session_on_the_server_even_if_the_token_was_copied(client) -> None:  # noqa: ANN001
    register(client)
    token = client.post("/auth/login", json=LOGIN).json()["token"]
    assert client.get("/children", headers=bearer(token)).status_code == 200
    assert client.post("/auth/logout", headers=bearer(token)).status_code == 204
    assert client.get("/children", headers=bearer(token)).status_code == 401  # bản chép của mã cũng chết
    assert client.get("/children").status_code == 401  # cookie đã bị xóa


def test_a_session_expires_after_12_hours(client, clock) -> None:  # noqa: ANN001
    token = client.post("/auth/register", json={"phone": "0912345678", "username": "an.me", "password": "matkhau123"}).json()["token"]
    clock.advance(hours=11, minutes=59)
    assert client.get("/children", headers=bearer(token)).status_code == 200
    clock.advance(minutes=2)
    assert client.get("/children", headers=bearer(token)).status_code == 401


def test_a_device_token_is_never_a_parent_session(client) -> None:  # noqa: ANN001
    from .helpers import enroll

    fam = enroll(client, register(client))
    assert client.get("/children", headers=bearer(fam.device_token)).status_code == 401
    assert client.get("/children", headers=bearer(fam.refresh_token)).status_code == 401
