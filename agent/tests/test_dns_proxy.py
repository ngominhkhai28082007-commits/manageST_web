"""Lát 5, D1 (đề F2.3, M1): DNS proxy cục bộ qua UDP và TCP. Máy DNS thượng nguồn là máy giả, nghe trên cổng cao."""

from __future__ import annotations

import asyncio
import shutil
import socket
import struct
import subprocess
import sys

import pytest

from ogk_agent.dns_proxy import FORMERR, NXDOMAIN, SERVFAIL, DnsProxy, candidate_ports, disable_udp_connreset, parse_query, reply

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

        for port in candidate_ports():  # DNS dùng cùng số cổng cho UDP và TCP
            try:
                self.tcp = await asyncio.start_server(tcp, "127.0.0.1", port)
            except OSError:
                continue
            try:
                self.udp, _ = await loop.create_datagram_endpoint(Udp, local_addr=("127.0.0.1", port))
                return "127.0.0.1", port
            except OSError:
                self.tcp.close()
                await self.tcp.wait_closed()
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
            subprocess.run, ["nslookup", "-timeout=3", "hoctructuyen.example.", "127.0.0.1"],  # chấm cuối: không nối hậu tố DNS
            capture_output=True, text=True, check=False,
        )
        assert "192.0.2.1" in result.stdout, result.stdout + result.stderr
    finally:
        await proxy.stop()


# ---- tự hồi phục: một lần nhận gói lỗi không được làm ổ cắm UDP điếc vĩnh viễn ----------------------------------------------


def fail_pending_receive(proxy: DnsProxy) -> None:
    """Giả hệ điều hành báo lỗi cho lần nhận gói đang chờ (Windows làm vậy với WSAECONNRESET, WSAENETRESET...).
    asyncio (Proactor, Python 3.12) khi đó chỉ gọi `error_received` và KHÔNG đặt lại lần nhận kế tiếp, nên ổ cắm điếc mãi mãi
    (TCP vẫn tốt): đúng triệu chứng đã gặp trên máy thật, khi mọi tên miền đều không phân giải được."""
    pending = getattr(proxy._udp, "_read_fut", None)  # noqa: SLF001
    if pending is None:
        pytest.skip("Chỉ có ở vòng lặp Proactor của Windows.")
    pending.set_exception(ConnectionResetError(10054, "An existing connection was forcibly closed by the remote host"))


async def test_a_failed_receive_does_not_leave_the_udp_socket_deaf(upstream) -> None:  # noqa: ANN001
    _fake, address = upstream
    proxy = DnsProxy([address], port=0, probe_timeout=0.3)
    await proxy.start()
    try:
        assert (await ask_udp(proxy.port, build_query(1, "truoc.example"))).endswith(ANSWER_IP)
        fail_pending_receive(proxy)
        await asyncio.sleep(1.5)  # kiểm (0,3 giây) rồi mở lại ổ cắm
        assert (await ask_udp(proxy.port, build_query(2, "sau.example"))).endswith(ANSWER_IP)
    finally:
        await proxy.stop()


@pytest.mark.skipif(sys.platform != "win32", reason="SIO_UDP_CONNRESET chỉ có ở Windows")
def test_a_udp_socket_no_longer_reports_the_icmp_reset_of_its_own_replies() -> None:
    """Bằng chứng trên máy (service.log, 23/11): `ConnectionResetError 10054` khi proxy nhận gói, sau khi trả lời một máy đã đóng cổng.
    Không tắt thì ổ cắm UDP trần cũng bị: đây là phép thử ở mức hệ điều hành, không qua asyncio."""

    def hear_after_replying_to_a_closed_port(disable: bool) -> str:
        server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            if disable:
                disable_udp_connreset(server)
            server.bind(("127.0.0.1", 0))
            server.settimeout(0.5)
            client.bind(("127.0.0.1", 0))
            client.sendto(b"hoi", server.getsockname())
            client.close()
            _data, addr = server.recvfrom(100)
            server.sendto(b"tra-loi", addr)  # vào cổng đã đóng: Windows nhận ICMP "không có cổng"
            try:
                server.recvfrom(100)
            except socket.timeout:
                return "yen"
            except ConnectionResetError:
                return "10054"
            return "co-goi"
        finally:
            server.close()

    assert hear_after_replying_to_a_closed_port(disable=False) == "10054"  # đúng là Windows có hành vi này
    assert hear_after_replying_to_a_closed_port(disable=True) == "yen"


async def test_reopening_really_closes_the_old_socket_so_the_port_is_free(upstream) -> None:  # noqa: ANN001
    """service.log: mở lại báo WinError 10048 (cổng còn bị giữ) 15 lần liền, vì asyncio quăng ngoại lệ ngay lúc đóng nên ổ cắm cũ
    không bao giờ được đóng. Proxy tự giữ ổ cắm để đóng thẳng."""
    _fake, address = upstream
    proxy = DnsProxy([address], port=0, probe_timeout=0.3)
    await proxy.start()
    try:
        old = proxy._udp_sock  # noqa: SLF001
        transport = proxy._udp  # noqa: SLF001
        transport.get_protocol().error_received = lambda exc: None  # giả như lỗi không được báo
        transport.close = transport.abort = lambda: None  # type: ignore[method-assign]  # giả asyncio đóng hỏng như trong nhật ký
        fail_pending_receive(proxy)
        await asyncio.sleep(0.1)
        assert await proxy._repair() is False  # noqa: SLF001 - phải mở lại được ngay, không dính 10048
        assert old.fileno() == -1  # ổ cắm cũ đã đóng thật
        assert (await ask_udp(proxy.port, build_query(5, "mo-lai.example"))).endswith(ANSWER_IP)
    finally:
        await proxy.stop()


async def test_the_watchdog_reopens_a_socket_that_went_deaf_without_any_error(upstream) -> None:  # noqa: ANN001
    """Điếc mà không có lỗi nào báo (nguyên nhân chưa biết): chính proxy hỏi mình mỗi chu kỳ, không trả lời thì mở lại ổ cắm."""
    _fake, address = upstream
    proxy = DnsProxy([address], port=0, probe_timeout=0.3)
    await proxy.start()
    try:
        proxy._udp.get_protocol().error_received = lambda exc: None  # noqa: SLF001 - giả như lỗi không được báo
        fail_pending_receive(proxy)
        await asyncio.sleep(0.1)
        with pytest.raises(asyncio.TimeoutError):
            await ask_udp(proxy.port, build_query(3, "diec.example"))  # đã điếc thật
        proxy.start_watchdog(interval=0.1)
        await asyncio.sleep(1.5)
        assert (await ask_udp(proxy.port, build_query(4, "het-diec.example"))).endswith(ANSWER_IP)
    finally:
        await proxy.stop()


async def test_the_watchdog_gives_up_and_says_so_when_reopening_does_not_help(upstream) -> None:  # noqa: ANN001
    """Không cứu được thì báo (agent trả DNS về như cũ để máy không mất mạng), chứ không im lặng để cả máy mất tên miền."""
    _fake, address = upstream
    proxy = DnsProxy([address], port=0)
    await proxy.start()
    gave_up: list[bool] = []

    async def never_healthy() -> bool:
        return False

    proxy._healthy = never_healthy  # type: ignore[method-assign]  # noqa: SLF001
    try:
        proxy.start_watchdog(interval=0.05, on_unhealthy=lambda: gave_up.append(True))
        await asyncio.sleep(1.5)
        assert gave_up == [True]  # đúng một lần
    finally:
        await proxy.stop()


async def test_port_zero_finds_a_port_even_when_windows_reserves_the_ports_it_hands_out(monkeypatch) -> None:  # noqa: ANN001
    """Windows cấp cổng liền nhau từ 49152 trở lên, và Hyper-V/WSL giữ riêng cả dải ở đó (đã gặp 170 cổng UDP liền nhau)."""
    open_udp = DnsProxy._open_udp  # noqa: SLF001

    async def refuse_reserved(self) -> None:  # noqa: ANN001
        if self.port >= 49152:
            raise PermissionError(10013, "Cổng bị Windows giữ riêng")
        await open_udp(self)

    monkeypatch.setattr(DnsProxy, "_open_udp", refuse_reserved)
    proxy = DnsProxy([("127.0.0.1", 9)], port=0)
    await proxy.start()
    try:
        assert 0 < proxy.port < 49152
    finally:
        await proxy.stop()


async def test_the_health_probe_is_not_counted_as_a_query_nor_sent_upstream(upstream) -> None:  # noqa: ANN001
    fake, address = upstream
    proxy = DnsProxy([address], port=0)
    await proxy.start()
    try:
        assert await proxy._healthy()  # noqa: SLF001
        assert proxy.stats["queries"] == 0 and fake.seen == []
    finally:
        await proxy.stop()
