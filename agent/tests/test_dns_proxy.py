"""Lát 5, D1 (đề F2.3, M1): DNS proxy cục bộ qua UDP và TCP. Máy DNS thượng nguồn là máy giả, nghe trên cổng cao."""

from __future__ import annotations

import asyncio
import shutil
import socket
import struct
import subprocess
import sys

import pytest

from ogk_agent.dns_proxy import FORMERR, NXDOMAIN, SERVFAIL, DnsProxy, parse_query, reply

ANSWER_IP = bytes([192, 0, 2, 1])


def build_query(qid: int, name: str, qtype: int = 1, flags: int = 0x0100) -> bytes:
    labels = b"".join(bytes([len(part)]) + part.encode() for part in name.split(".")) + b"\0"
    return struct.pack("!HHHHHH", qid, flags, 1, 0, 0, 0) + labels + struct.pack("!HH", qtype, 1)


def a_answer(query_bytes: bytes) -> bytes:
    """Câu trả lời giả: một bản ghi A 192.0.2.1, TTL 60, tên trỏ về câu hỏi (con trỏ nén 0xC00C)."""
    query = parse_query(query_bytes)
    record = struct.pack("!HHHIH", 0xC00C, 1, 1, 60, 4) + ANSWER_IP
    return reply(query_bytes, query, 0, record, 1)


class FakeUpstream:
    """Máy DNS thượng nguồn giả: trả bản ghi A cho mọi câu hỏi, qua cả UDP lẫn TCP. `silent` thì không trả lời (giả máy chết)."""

    def __init__(self, silent: bool = False) -> None:
        self.silent = silent
        self.seen: list[str] = []

    async def start(self) -> tuple[str, int]:
        loop = asyncio.get_running_loop()
        upstream = self

        class Udp(asyncio.DatagramProtocol):
            def connection_made(self, transport) -> None:  # noqa: ANN001
                self.transport = transport

            def datagram_received(self, data: bytes, addr) -> None:  # noqa: ANN001
                upstream.seen.append("udp")
                if not upstream.silent:
                    self.transport.sendto(a_answer(data), addr)

        async def tcp(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
            (length,) = struct.unpack("!H", await reader.readexactly(2))
            data = await reader.readexactly(length)
            upstream.seen.append("tcp")
            answer = a_answer(data)
            writer.write(struct.pack("!H", len(answer)) + answer)
            await writer.drain()
            writer.close()

        # DNS dùng cùng số cổng cho UDP và TCP. Cổng UDP hệ điều hành cấp có thể đang bị chương trình khác dùng ở TCP: thử cổng khác.
        for _ in range(20):
            self.udp, _ = await loop.create_datagram_endpoint(Udp, local_addr=("127.0.0.1", 0))
            port = self.udp.get_extra_info("sockname")[1]
            try:
                self.tcp = await asyncio.start_server(tcp, "127.0.0.1", port)
                return "127.0.0.1", port
            except OSError:
                self.udp.close()
        raise OSError("Không tìm được cổng trống cho cả UDP và TCP.")

    async def stop(self) -> None:
        self.udp.close()
        self.tcp.close()
        await self.tcp.wait_closed()


async def ask_udp(port: int, data: bytes) -> bytes:
    loop = asyncio.get_running_loop()
    done: asyncio.Future = loop.create_future()

    class Client(asyncio.DatagramProtocol):
        def datagram_received(self, data: bytes, addr) -> None:  # noqa: ANN001
            done.set_result(data)

    transport, _ = await loop.create_datagram_endpoint(Client, remote_addr=("127.0.0.1", port))
    transport.sendto(data)
    try:
        return await asyncio.wait_for(done, 5)
    finally:
        transport.close()


@pytest.fixture
async def upstream():
    server = FakeUpstream()
    address = await server.start()
    yield server, address
    await server.stop()


# ---- đọc gói -------------------------------------------------------------------------------------------------------


def test_a_normal_query_is_read_and_its_name_normalised() -> None:
    query = parse_query(build_query(0x1234, "WWW.Hoc.Example", qtype=28))
    assert (query.id, query.name, query.qtype, query.qclass) == (0x1234, "www.hoc.example", 28, 1)


def test_anything_that_is_not_a_plain_query_is_refused() -> None:
    good = build_query(1, "a.example")
    assert parse_query(build_query(1, "a.example", flags=0x8000)) is None  # đây là câu trả lời, không phải câu hỏi
    assert parse_query(good[:15]) is None  # cụt
    assert parse_query(good[:12] + b"\xc0\x0c" + good[-4:]) is None  # con trỏ nén trong câu hỏi
    assert parse_query(build_query(1, ".".join(["a" * 63] * 4) + ".example")) is None  # tên dài quá 255
    two_questions = bytearray(good)
    two_questions[5] = 2
    assert parse_query(bytes(two_questions)) is None


# ---- chuyển tiếp -----------------------------------------------------------------------------------------------------


async def test_queries_are_forwarded_over_udp_and_tcp_and_keep_their_id(upstream) -> None:  # noqa: ANN001
    fake, address = upstream
    proxy = DnsProxy([address], port=0)
    await proxy.start()
    try:
        answer = await ask_udp(proxy.port, build_query(0xBEEF, "hoctructuyen.example"))
        assert answer[:2] == b"\xbe\xef" and answer.endswith(ANSWER_IP)

        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        query = build_query(0xCAFE, "tintuc.example")
        writer.write(struct.pack("!H", len(query)) + query)
        (length,) = struct.unpack("!H", await reader.readexactly(2))
        answer = await reader.readexactly(length)
        writer.close()
        assert answer[:2] == b"\xca\xfe" and answer.endswith(ANSWER_IP)
        assert fake.seen == ["udp", "tcp"]  # hỏi bằng TCP thì cũng hỏi lên bằng TCP
        assert proxy.stats == {"queries": 2, "answered_locally": 0, "rewritten": 0, "forwarded": 2, "failed": 0}
    finally:
        await proxy.stop()


async def test_the_policy_hook_answers_without_asking_anyone(upstream) -> None:  # noqa: ANN001
    fake, address = upstream
    proxy = DnsProxy([address], port=0, decide=lambda q, data: reply(data, q, NXDOMAIN) if q.name.endswith("game.example") else None)
    await proxy.start()
    try:
        blocked = await ask_udp(proxy.port, build_query(7, "www.game.example"))
        assert blocked[:2] == b"\x00\x07" and blocked[3] & 0x0F == NXDOMAIN
        assert fake.seen == []  # không hỏi thượng nguồn
        assert (await ask_udp(proxy.port, build_query(8, "hoc.example"))).endswith(ANSWER_IP)
    finally:
        await proxy.stop()


async def test_a_dead_upstream_falls_back_to_the_next_then_servfail(upstream) -> None:  # noqa: ANN001
    _fake, good = upstream
    dead = FakeUpstream(silent=True)
    dead_address = await dead.start()
    proxy = DnsProxy([dead_address, good], port=0, timeout=0.3)
    only_dead = DnsProxy([dead_address], port=0, timeout=0.3)
    await proxy.start()
    await only_dead.start()
    try:
        assert (await ask_udp(proxy.port, build_query(9, "a.example"))).endswith(ANSWER_IP)
        failed = await ask_udp(only_dead.port, build_query(10, "a.example"))
        assert failed[3] & 0x0F == SERVFAIL
    finally:
        await proxy.stop()
        await only_dead.stop()
        await dead.stop()


async def test_garbage_gets_a_format_error() -> None:
    proxy = DnsProxy([("127.0.0.1", 9)], port=0)
    await proxy.start()
    try:
        answer = await ask_udp(proxy.port, b"\x12\x34" + b"\x00" * 10 + b"\x05abc")
        assert answer[:2] == b"\x12\x34" and answer[3] & 0x0F == FORMERR
    finally:
        await proxy.stop()


@pytest.mark.skipif(sys.platform != "win32" or shutil.which("nslookup") is None, reason="Cần nslookup của Windows")
async def test_windows_nslookup_resolves_through_the_proxy_on_the_real_port_53(upstream) -> None:  # noqa: ANN001
    """`nslookup` thật của Windows hỏi 127.0.0.1:53 và nhận câu trả lời của thượng nguồn qua proxy. Mở cổng 53 trên Windows không
    cần quyền quản trị; dịch vụ ICS có thể đang nghe 0.0.0.0:53 nhưng địa chỉ cụ thể 127.0.0.1 vẫn mở được. Cổng bận hẳn thì bỏ qua.
    (`nslookup -port=` của Windows không gửi tới cổng khác 53 trên máy thử, nên không dùng cổng cao.)"""
    _fake, address = upstream
    proxy = DnsProxy([address], port=53)
    try:
        await proxy.start()
    except OSError:
        pytest.skip("Cổng 127.0.0.1:53 đang bận.")
    try:
        result = await asyncio.to_thread(
            subprocess.run, ["nslookup", "-timeout=3", "hoctructuyen.example", "127.0.0.1"],
            capture_output=True, text=True, check=False,
        )
        assert "192.0.2.1" in result.stdout, result.stdout + result.stderr
    finally:
        await proxy.stop()
