"""Cầu nối tới OGK-Server: đúng đường dẫn, đúng token, và ánh xạ lỗi thành các trường hợp agent phải phân biệt."""

from __future__ import annotations

import json

import httpx
import pytest

from ogk_agent.api import ApiError, Revoked, ServerClient, Unauthorized, Unreachable, ws_url


def client_for(handler, token: str | None = "ogk_tok") -> ServerClient:  # noqa: ANN001
    return ServerClient("http://server", token, transport=httpx.MockTransport(handler))


async def test_heartbeat_sends_device_token_and_camel_case_body() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(path=request.url.path, auth=request.headers["authorization"], body=json.loads(request.content))
        return httpx.Response(200, json={"serverTime": "t", "latestPolicyVersion": 3, "policyStale": False, "commands": []})

    reply = await client_for(handler).heartbeat(3, "0.1.0")
    assert seen == {"path": "/events/heartbeat", "auth": "Bearer ogk_tok", "body": {"policyVersion": 3, "appVersion": "0.1.0"}}
    assert reply["policyStale"] is False


async def test_policy_uses_etag_and_treats_304_as_unchanged() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["if-none-match"] == '"3"'
        return httpx.Response(304)

    assert await client_for(handler).fetch_policy(3) is None


async def test_policy_first_download_sends_no_etag() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert "if-none-match" not in request.headers
        return httpx.Response(200, json={"version": 1, "dailyQuota": {}})

    assert (await client_for(handler).fetch_policy(0))["version"] == 1


async def test_pairing_calls_carry_no_token() -> None:
    paths: list[tuple[str, bool]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append((request.url.path, "authorization" in request.headers))
        return httpx.Response(200, json={"claimToken": "c", "agreed": True, "deviceToken": "ogk_x", "deviceId": "d"})

    client = client_for(handler, token=None)
    await client.claim("123456")
    await client.consent("c", True)
    assert paths == [("/enroll/claim", False), ("/enroll/consent", False)]


async def test_send_events_posts_the_batch() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/events"
        assert json.loads(request.content) == {"events": [{"clientEventId": "e1"}]}
        return httpx.Response(200, json={"accepted": 1, "duplicates": 0, "rejected": 0})

    assert (await client_for(handler).send_events([{"clientEventId": "e1"}]))["accepted"] == 1


async def test_ack_posts_the_state() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/commands/c1/ack"
        assert json.loads(request.content) == {"state": "applied"}
        return httpx.Response(200, json={})

    await client_for(handler).ack("c1", "applied")


async def test_403_means_the_device_is_no_longer_managed() -> None:
    with pytest.raises(Revoked):
        await client_for(lambda r: httpx.Response(403, json={"detail": "Thiết bị này đã ngừng được quản lý"})).heartbeat(0, "x")


async def test_401_means_the_token_is_not_valid() -> None:
    with pytest.raises(Unauthorized):
        await client_for(lambda r: httpx.Response(401, json={"detail": "Token thiết bị không hợp lệ."})).heartbeat(0, "x")


async def test_other_4xx_keeps_the_server_message() -> None:
    with pytest.raises(ApiError) as caught:
        await client_for(lambda r: httpx.Response(404, json={"detail": "Mã chưa đúng. Kiểm tra lại 6 số."})).claim("000000")
    assert caught.value.status == 404
    assert "Mã chưa đúng" in str(caught.value)


async def test_server_errors_and_dead_networks_are_retryable() -> None:
    with pytest.raises(Unreachable):
        await client_for(lambda r: httpx.Response(503)).heartbeat(0, "x")

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("không kết nối được", request=request)

    with pytest.raises(Unreachable):
        await client_for(down).heartbeat(0, "x")


def test_websocket_url_follows_the_http_scheme() -> None:
    assert ws_url("http://192.168.1.5:8000") == "ws://192.168.1.5:8000/ws/agent"
    assert ws_url("https://ogk.example/") == "wss://ogk.example/ws/agent"
