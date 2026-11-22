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


def _pair_with_fingerprint(client, fingerprint: str) -> dict:  # noqa: ANN001
    parent = register(client)
    body = {"childName": "Bé An", "birthYear": 2015, "deviceName": "Máy của An", "os": "Windows 11", "parentAgrees": True}
    code = client.post("/enroll/start", headers=parent, json=body).json()["code"]
    claim = client.post("/enroll/claim", json={"code": code, "deviceFingerprint": fingerprint}).json()
    return client.post("/enroll/consent", json={"claimToken": claim["claimToken"], "agree": True}).json()


def test_a_refresh_token_copied_to_another_machine_is_refused(client) -> None:  # noqa: ANN001
    """Đề mục 4.3 P1: máy gửi dấu vân tay lúc nhập mã; token làm mới chỉ đổi được token mới khi đi cùng đúng dấu vân tay đó."""
    mine, other = "a" * 64, "b" * 64
    tokens = _pair_with_fingerprint(client, mine)
    ok = client.post("/enroll/refresh", json={"refreshToken": tokens["refreshToken"], "deviceFingerprint": mine})
    assert ok.status_code == 200
    for wrong in (other, None):
        stolen = client.post("/enroll/refresh", json={"refreshToken": tokens["refreshToken"], "deviceFingerprint": wrong})
        assert stolen.status_code == 401 and "máy khác" in stolen.json()["detail"]


def test_the_fingerprint_is_a_hash_and_never_shown(client) -> None:  # noqa: ANN001
    import json

    assert client.post("/enroll/claim", json={"code": "AAAA2222", "deviceFingerprint": "MachineGuid-that"}).status_code == 422
    parent = register(client, username="binh.bo", phone="0912345679")
    body = {"childName": "Bé Bình", "birthYear": 2016, "deviceName": "Máy của Bình", "os": "Windows 11", "parentAgrees": True}
    code = client.post("/enroll/start", headers=parent, json=body).json()["code"]
    claim = client.post("/enroll/claim", json={"code": code, "deviceFingerprint": "c" * 64}).json()
    tokens = client.post("/enroll/consent", json={"claimToken": claim["claimToken"], "agree": True}).json()
    device = bearer(tokens["accessToken"])
    seen = [client.get("/devices", headers=parent), client.get("/sync/parent", headers=parent), client.get("/sync/device", headers=device),
            client.get("/transparency", headers=device)]
    assert all(r.status_code == 200 for r in seen)
    assert all("c" * 64 not in json.dumps(r.json()) for r in seen)  # không ai xem được, kể cả bố mẹ


def test_the_chime_channel_needs_an_access_token(client) -> None:  # noqa: ANN001
    fam = family(client)
    with pytest.raises(WebSocketDisconnect) as closed, client.websocket_connect(f"/ws/agent?token={fam.refresh_token}") as ws:
        ws.receive_text()
    assert closed.value.code == 4401
    with client.websocket_connect(f"/ws/agent?token={fam.device_token}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"
