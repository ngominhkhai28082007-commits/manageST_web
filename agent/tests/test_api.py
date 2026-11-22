"""Cầu nối tới OGK-Server: đúng đường dẫn, đúng token, và ánh xạ lỗi thành các trường hợp agent phải phân biệt."""

from __future__ import annotations

import json

import httpx
import pytest

from ogk_agent.api import ApiError, Revoked, ServerClient, Unauthorized, Unreachable, ws_url


def with_refresh(handler):  # noqa: ANN001, ANN201
    """Máy chủ giả trả token truy cập "ogka_acc" cho token làm mới "ogk_tok"; mọi đường khác do `handler` trả lời."""

    def answer(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/enroll/refresh":
            assert "authorization" not in request.headers and json.loads(request.content) == {"refreshToken": "ogk_tok"}
            return httpx.Response(200, json={"accessToken": "ogka_acc", "expiresIn": 900})
        return handler(request)

    return answer


def client_for(handler, token: str | None = "ogk_tok") -> ServerClient:  # noqa: ANN001
    return ServerClient("http://server", token, transport=httpx.MockTransport(with_refresh(handler)))


async def test_heartbeat_sends_device_token_and_camel_case_body() -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(path=request.url.path, auth=request.headers["authorization"], body=json.loads(request.content))
        return httpx.Response(200, json={"serverTime": "t", "latestPolicyVersion": 3, "policyStale": False, "commands": []})

    reply = await client_for(handler).heartbeat(3, "0.1.0")
    assert seen == {"path": "/events/heartbeat", "auth": "Bearer ogka_acc", "body": {"policyVersion": 3, "appVersion": "0.1.0"}}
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
        return httpx.Response(200, json={"claimToken": "c", "agreed": True, "refreshToken": "ogk_x", "deviceId": "d"})

    client = client_for(handler, token=None)
    await client.claim("123456")
    await client.consent("c", True)
    assert paths == [("/enroll/claim", False), ("/enroll/consent", False)]


# ---- cặp token (E2, đề F5.4) ---------------------------------------------------------------------------------


class Steady:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def counting_server() -> tuple[list[str], object]:
    """Máy chủ giả: mỗi lần làm mới cấp token "ogka_1", "ogka_2"...; ghi lại token mỗi lệnh gọi dữ liệu mang theo."""
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/enroll/refresh":
            calls.append("refresh")
            return httpx.Response(200, json={"accessToken": f"ogka_{calls.count('refresh')}", "expiresIn": 900})
        calls.append(request.headers["authorization"])
        return httpx.Response(200, json={})

    return calls, handler


async def test_one_access_token_serves_many_calls_and_a_new_one_is_fetched_before_it_expires() -> None:
    calls, handler = counting_server()
    client = ServerClient("http://server", "ogk_tok", transport=httpx.MockTransport(handler))
    client.steady = steady = Steady()
    await client.ack("c1", "applied")
    await client.ack("c2", "applied")
    steady.now = 900 - 61  # còn hơn 60 giây: vẫn dùng
    await client.ack("c3", "applied")
    steady.now = 900 - 59  # còn dưới 60 giây: xin mới trước khi gửi
    await client.ack("c4", "applied")
    assert calls == ["refresh", "Bearer ogka_1", "Bearer ogka_1", "Bearer ogka_1", "refresh", "Bearer ogka_2"]


async def test_a_rejected_access_token_is_replaced_and_the_call_retried_once() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/enroll/refresh":
            calls.append("refresh")
            return httpx.Response(200, json={"accessToken": f"ogka_{calls.count('refresh')}", "expiresIn": 900})
        calls.append(request.headers["authorization"])
        ok = request.headers["authorization"] == "Bearer ogka_2"  # máy chủ đã quên token đầu (ví dụ đổi khóa)
        return httpx.Response(200 if ok else 401, json={} if ok else {"detail": "Token truy cập đã hết hạn."})

    client = ServerClient("http://server", "ogk_tok", transport=httpx.MockTransport(handler))
    await client.ack("c1", "applied")
    assert calls == ["refresh", "Bearer ogka_1", "refresh", "Bearer ogka_2"]


async def test_calls_at_the_same_time_share_one_refresh() -> None:
    import asyncio

    calls, handler = counting_server()
    client = ServerClient("http://server", "ogk_tok", transport=httpx.MockTransport(handler))
    await asyncio.gather(*(client.ack(f"c{i}", "applied") for i in range(5)))
    assert calls.count("refresh") == 1


async def test_a_refused_refresh_token_means_unpaired_or_revoked() -> None:
    for status, error in ((401, Unauthorized), (403, Revoked)):
        transport = httpx.MockTransport(lambda r, s=status: httpx.Response(s, json={"detail": "x"}))
        with pytest.raises(error):
            await ServerClient("http://server", "ogk_tok", transport=transport).heartbeat(0, "x")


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


# ---- dấu vân tay của máy (E3, đề mục 4.3 P1) ----------------------------------------------------------------


async def test_the_fingerprint_goes_with_the_code_and_with_every_refresh() -> None:
    bodies: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append((request.url.path, json.loads(request.content or b"{}")))
        if request.url.path == "/enroll/refresh":
            return httpx.Response(200, json={"accessToken": "ogka_1", "expiresIn": 900})
        return httpx.Response(200, json={"claimToken": "c"})

    fp = "f" * 64
    await ServerClient("http://server", transport=httpx.MockTransport(handler), fingerprint=fp).claim("ABCD2345")
    await ServerClient("http://server", "ogk_tok", transport=httpx.MockTransport(handler), fingerprint=fp).ack("c1", "applied")
    assert bodies[0] == ("/enroll/claim", {"code": "ABCD2345", "deviceFingerprint": fp})
    assert bodies[1] == ("/enroll/refresh", {"refreshToken": "ogk_tok", "deviceFingerprint": fp})


def test_the_fingerprint_is_a_salted_hash_of_the_machine_id_not_the_id_itself() -> None:
    from ogk_agent.fingerprint import from_machine_id, machine_fingerprint

    guid = "5f1d3c2a-0000-4b6e-9a7d-123456789abc"
    fp = from_machine_id(guid)
    assert len(fp) == 64 and guid not in fp and fp == from_machine_id(guid.upper())  # cùng máy thì cùng dấu
    assert from_machine_id(guid) != from_machine_id("another-machine")
    current = machine_fingerprint()
    assert current is None or (len(current) == 64 and current == machine_fingerprint())  # ổn định giữa các lần đọc
