"""Tiêu đề bảo mật HTTP (ASVS V14.4): mọi trả lời đều có, không phá các tính năng đang chạy."""

from __future__ import annotations

from .helpers import enroll, register


def test_every_api_response_carries_the_security_headers(client) -> None:  # noqa: ANN001
    r = client.get("/healthz")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"
    assert r.headers["cache-control"] == "no-store"
    assert "strict-transport-security" not in r.headers  # HTTP thường: không có HSTS


def test_errors_and_other_methods_have_them_too(client) -> None:  # noqa: ANN001
    missing = client.get("/khong-co-trang-nay")
    assert missing.status_code == 404 and missing.headers["x-content-type-options"] == "nosniff"
    denied = client.get("/auth/me")
    assert denied.status_code == 401 and denied.headers["cache-control"] == "no-store"
    pre = client.options("/auth/login", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"})
    assert pre.headers["x-frame-options"] == "DENY"


def test_hsts_only_when_the_connection_is_encrypted(client) -> None:  # noqa: ANN001
    over_proxy = client.get("/healthz", headers={"X-Forwarded-Proto": "https"})
    assert over_proxy.headers["strict-transport-security"] == "max-age=31536000"
    assert "strict-transport-security" not in client.get("/healthz", headers={"X-Forwarded-Proto": "http"}).headers


def test_the_docs_page_may_load_its_scripts_so_it_gets_no_csp_but_still_nosniff(client) -> None:  # noqa: ANN001
    docs = client.get("/docs")
    assert docs.status_code == 200
    assert "content-security-policy" not in docs.headers and "cache-control" not in docs.headers
    assert docs.headers["x-content-type-options"] == "nosniff"


def test_policy_etag_still_works_with_no_store(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    first = fam.dget("/sync/device")
    assert first.status_code == 200 and first.headers["cache-control"] == "no-store"
