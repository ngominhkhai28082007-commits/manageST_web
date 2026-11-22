"""Proxy HTTP/HTTPS cục bộ (đề F2, điểm cộng): chặn theo đường dẫn với http://, theo tên miền với https://, không giải mã gì."""

from __future__ import annotations

import asyncio

from ogk_agent.domain_filter import DomainFilter
from ogk_agent.http_proxy import HttpProxy, path_blocked

RULES = ["youtube.com/shorts", "trang.example/bai-cam"]


def test_path_rules_match_on_label_and_slash_boundaries() -> None:
    assert path_blocked("www.youtube.com", "/shorts/abc", RULES) == "youtube.com/shorts"
    assert path_blocked("youtube.com", "/shorts", RULES) == "youtube.com/shorts"
    assert path_blocked("youtube.com", "/shortsfan", RULES) is None  # không cắt giữa chừng một đoạn đường dẫn
    assert path_blocked("notyoutube.com", "/shorts", RULES) is None  # không cắt giữa chừng một nhãn tên miền
    assert path_blocked("youtube.com", "/watch", RULES) is None


def _filter(enforcing: bool = True, noted: list | None = None) -> DomainFilter:
    policy = {"domainMode": "blocklist", "domains": ["game.example"], "blockedPaths": RULES, "categoryRules": {}, "allowDomains": []}
    return DomainFilter(lambda: policy, enforcing=lambda: enforcing, on_block=(noted.append if noted is not None else lambda n: None))


def test_the_proxy_decision_uses_the_same_policy_as_dns_and_only_logs_the_domain() -> None:
    noted: list[str] = []
    decide = _filter(noted=noted).reason_for
    assert decide("m.game.example", None) == "Bố mẹ đã chặn trang web này."
    assert decide("trang.example", "/bai-cam/1") == "Bố mẹ đã chặn phần trang.example/bai-cam của trang này."
    assert decide("trang.example", "/bai-hoc") is None
    assert decide("trang.example", None) is None  # https://: không biết đường dẫn thì chỉ xét tên miền
    assert noted == ["m.game.example", "trang.example"]  # ghi tên miền, không bao giờ ghi đường dẫn


def test_without_enforce_nothing_is_blocked_but_it_is_still_noted() -> None:
    noted: list[str] = []
    assert _filter(enforcing=False, noted=noted).reason_for("game.example", None) is None
    assert noted == ["game.example"]


# ---- chạy thật qua socket -------------------------------------------------------------------------------------


async def _origin() -> tuple[asyncio.Server, list[bytes]]:
    """Máy chủ trang web giả: trả lời mọi yêu cầu http, và với đường hầm thì trả lại đúng những gì nhận được."""
    seen: list[bytes] = []

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        first = await reader.read(4096)
        seen.append(first)
        if first.startswith(b"GET "):
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nxin ch")
        else:
            writer.write(b"echo:" + first)
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", 0)
    return server, seen


async def _ask(port: int, raw: bytes, then: bytes = b"") -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(raw)
    await writer.drain()
    if then:
        await reader.readuntil(b"\r\n\r\n")
        writer.write(then)
        await writer.drain()
    data = await asyncio.wait_for(reader.read(), 5)
    writer.close()
    return data


async def test_http_pages_are_forwarded_or_blocked_by_path_and_https_by_domain() -> None:
    origin, seen = await _origin()
    origin_port = origin.sockets[0].getsockname()[1]
    connect = lambda host, port: asyncio.open_connection("127.0.0.1", origin_port)  # noqa: E731 - mọi tên miền về máy giả
    proxy = HttpProxy(_filter().reason_for, port=0, connect=connect)
    await proxy.start()
    try:
        ok = await _ask(proxy.port, b"GET http://trang.example/bai-hoc?x=1 HTTP/1.1\r\nHost: trang.example\r\nProxy-Connection: keep-alive\r\n\r\n")
        assert ok.startswith(b"HTTP/1.1 200 OK") and ok.endswith(b"xin ch")
        sent = seen[-1].decode()
        assert sent.startswith("GET /bai-hoc?x=1 HTTP/1.1\r\n") and "Proxy-Connection" not in sent and "Connection: close" in sent

        blocked = await _ask(proxy.port, b"GET http://trang.example/bai-cam/2 HTTP/1.1\r\nHost: trang.example\r\n\r\n")
        assert blocked.startswith(b"HTTP/1.1 403") and "trang.example/bai-cam".encode() in blocked
        assert len(seen) == 1  # trang bị chặn không hề được hỏi tới

        refused = await _ask(proxy.port, b"CONNECT game.example:443 HTTP/1.1\r\nHost: game.example:443\r\n\r\n")
        assert refused.startswith(b"HTTP/1.1 403")
        tunnel = await _ask(proxy.port, b"CONNECT trang.example:443 HTTP/1.1\r\nHost: trang.example:443\r\n\r\n", then=b"\x16\x03\x01 tls")
        assert tunnel == b"echo:\x16\x03\x01 tls"  # nối thẳng, proxy không đọc được gì bên trong

        bad = await _ask(proxy.port, b"GET /khong-day-du HTTP/1.1\r\n\r\n")
        assert bad.startswith(b"HTTP/1.1 400")
    finally:
        await proxy.stop()
        origin.close()
        await origin.wait_closed()
