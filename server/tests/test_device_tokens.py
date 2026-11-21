"""Cặp token của thiết bị (E2, đề F5.4 và mục 4.3 P1): token truy cập 15 phút cho mọi API, token làm mới để xin token mới,
thu hồi có hiệu lực ngay."""

from __future__ import annotations

from datetime import timedelta

import jwt
import pytest
from starlette.websockets import WebSocketDisconnect

from .conftest import START
from .helpers import bearer, enroll, register

SECRET = "test-secret-key-test-secret-key-0123456789"  # conftest.make_settings


def family(client):  # noqa: ANN001, ANN201
    return enroll(client, register(client))


def refresh(client, token: str):  # noqa: ANN001, ANN201
    return client.post("/enroll/refresh", json={"refreshToken": token})


def test_an_access_token_lasts_15_minutes_and_the_refresh_token_gets_a_new_one(client, clock) -> None:  # noqa: ANN001
    fam = family(client)
    assert fam.dpost("/events/heartbeat", {"policyVersion": 0, "appVersion": "0.1"}).status_code == 200
    clock.advance(minutes=15, seconds=1)
    expired = fam.dpost("/events/heartbeat", {"policyVersion": 0, "appVersion": "0.1"})
    assert expired.status_code == 401 and "hết hạn" in expired.json()["detail"]

    fresh = refresh(client, fam.refresh_token)
    assert fresh.status_code == 200 and fresh.json()["expiresIn"] == 900
    heartbeat = client.post("/events/heartbeat", headers=bearer(fresh.json()["accessToken"]), json={"policyVersion": 0, "appVersion": "0.1"})
    assert heartbeat.status_code == 200


def test_the_refresh_token_only_buys_access_tokens(client) -> None:  # noqa: ANN001
    fam = family(client)
    assert client.post("/events", headers=bearer(fam.refresh_token), json={"events": []}).status_code == 401
    assert refresh(client, fam.device_token).status_code == 401  # token truy cập không đổi được thành token mới
    assert refresh(client, "ogk_khong-ton-tai").status_code == 401


def test_device_and_parent_tokens_never_open_each_others_doors(client) -> None:  # noqa: ANN001
    fam = family(client)
    assert client.get("/children", headers=fam.device).status_code == 401
    assert client.get("/children", headers=bearer(fam.refresh_token)).status_code == 401
    assert client.post("/events", headers=fam.parent, json={"events": []}).status_code == 401


def test_an_access_token_forged_with_the_parent_signing_key_is_refused(client) -> None:  # noqa: ANN001
    """Token thiết bị ký bằng khóa riêng dẫn xuất từ khóa bí mật: ai lấy được cách ký token phụ huynh cũng không giả được token máy."""
    fam = family(client)
    payload = {"sub": fam.device_id, "typ": "device", "iat": int(START.timestamp()), "exp": int((START + timedelta(minutes=15)).timestamp())}
    forged = "ogka_" + jwt.encode(payload, SECRET, algorithm="HS256")
    assert client.post("/events", headers=bearer(forged), json={"events": []}).status_code == 401
    tampered = fam.device_token[:-2] + ("AA" if not fam.device_token.endswith("AA") else "BB")
    assert client.post("/events", headers=bearer(tampered), json={"events": []}).status_code == 401


def _revoke(fam) -> None:  # noqa: ANN001
    request = fam.dpost("/requests", {"kind": "revoke"}).json()
    assert fam.post(f"/requests/{request['id']}/confirm-revoke").status_code == 200


def test_revoking_stops_the_device_at_once_not_after_15_minutes(client) -> None:  # noqa: ANN001
    fam = family(client)
    _revoke(fam)
    assert fam.dpost("/events", {"events": []}).status_code == 403  # token truy cập còn hạn nhưng máy đã thu hồi
    assert refresh(client, fam.refresh_token).status_code == 403  # và không xin được token mới


def test_the_chime_channel_needs_an_access_token(client) -> None:  # noqa: ANN001
    fam = family(client)
    with pytest.raises(WebSocketDisconnect) as closed, client.websocket_connect(f"/ws/agent?token={fam.refresh_token}") as ws:
        ws.receive_text()
    assert closed.value.code == 4401
    with client.websocket_connect(f"/ws/agent?token={fam.device_token}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"
