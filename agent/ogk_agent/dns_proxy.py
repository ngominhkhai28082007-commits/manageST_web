"""DNS proxy cục bộ (lát 5, đề F2.3, M1): nghe 127.0.0.1:53 qua UDP và TCP, chuyển truy vấn lên máy DNS thượng nguồn.

Luồng (workflow.md mục 3.10): trình duyệt -> stub resolver của Windows -> proxy này -> (không bị chặn) máy DNS thượng nguồn.
`decide` là chỗ gắn chính sách (D2): trả về một gói trả lời dựng sẵn (ví dụ NXDOMAIN) thì proxy trả luôn, không hỏi ai.

Tự đọc gói DNS ở mức tối thiểu (RFC 1035): phần đầu 12 byte và một câu hỏi. Không ghi tên miền vào nhật ký (dữ liệu tối thiểu):
chỉ đếm số truy vấn. Không có bộ đệm riêng: dịch vụ DNS Client của Windows đã đệm theo TTL."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import random
import secrets
import socket
import struct
import sys
from collections.abc import Callable
from dataclasses import dataclass

log = logging.getLogger("ogk_agent")

#: WSAIoctl: mặc định Windows báo `WSAECONNRESET` (10054) cho lần nhận gói kế tiếp khi một gói UDP mình gửi đi nhận về ICMP "cổng
#: không tồn tại". Với máy chủ UDP (trả lời một máy hỏi đã đóng cổng, ví dụ `nslookup` hết giờ) đó là lỗi giả, mà asyncio gặp lỗi
#: khi nhận gói thì ngừng nhận vĩnh viễn.
SIO_UDP_CONNRESET = 0x9800000C


def disable_udp_connreset(sock: socket.socket) -> None:
    """Bảo Windows đừng báo ICMP "không có cổng" của gói đã gửi đi thành lỗi của lần nhận gói sau. Chỗ khác thì không làm gì."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    ws2 = ctypes.WinDLL("ws2_32", use_last_error=True)
    ws2.WSAIoctl.argtypes = [ctypes.c_size_t, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
                             ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p]
    ws2.WSAIoctl.restype = ctypes.c_int
    off, returned = wintypes.DWORD(0), wintypes.DWORD(0)
    if ws2.WSAIoctl(sock.fileno(), SIO_UDP_CONNRESET, ctypes.byref(off), ctypes.sizeof(off), None, 0, ctypes.byref(returned), None, None):
        raise ctypes.WinError(ctypes.get_last_error())

HEADER = struct.Struct("!HHHHHH")
QR, OPCODE_MASK, TC, RD, RA = 0x8000, 0x7800, 0x0200, 0x0100, 0x0080
NOERROR, FORMERR, SERVFAIL, NXDOMAIN, REFUSED = 0, 1, 2, 3, 5
MAX_NAME = 255
UPSTREAM_TIMEOUT = 2.0
TCP_TIMEOUT = 10.0
#: Tên dành riêng để proxy tự hỏi mình (xem `_healthy`): `.invalid` không bao giờ có thật, và proxy trả lời ngay, không hỏi ai.
HEALTH_NAME = "ogk-selftest.invalid"
PROBE_TIMEOUT = 1.0
WATCHDOG_INTERVAL = 10.0
WATCHDOG_RETRY = 2.0
#: Mở lại ổ cắm chừng này lần liên tiếp mà vẫn điếc thì thôi, báo để agent trả DNS về như cũ.
WATCHDOG_MAX_FAILURES = 3


@dataclass(frozen=True)
class Query:
    id: int
    flags: int
    #: Tên đã chuẩn hóa: chữ thường, không dấu chấm cuối.
    name: str
    qtype: int
    qclass: int
    #: Vị trí hết phần câu hỏi trong gói (để chép nguyên câu hỏi vào câu trả lời dựng sẵn).
    end: int


def parse_query(data: bytes) -> Query | None:
    """Đọc một truy vấn chuẩn có đúng một câu hỏi. Không phải truy vấn chuẩn (là câu trả lời, opcode khác, nhiều câu hỏi, tên hỏng) thì None."""
    if len(data) < HEADER.size:
        return None
    qid, flags, qdcount, _an, _ns, _ar = HEADER.unpack_from(data)
    if flags & QR or flags & OPCODE_MASK or qdcount != 1:
        return None
    labels, pos = [], HEADER.size
    while True:
        if pos >= len(data):
            return None
        length = data[pos]
        if length == 0:
            pos += 1
            break
        if length & 0xC0:  # con trỏ nén tên: câu hỏi của truy vấn không bao giờ cần, từ chối cho đơn giản và an toàn
            return None
        label = data[pos + 1 : pos + 1 + length]
        if len(label) != length:
            return None
        labels.append(label)
        pos += 1 + length
    if pos + 4 > len(data) or sum(len(label) + 1 for label in labels) + 1 > MAX_NAME:
        return None
    qtype, qclass = struct.unpack_from("!HH", data, pos)
    name = b".".join(labels).decode("ascii", errors="replace").lower()
    return Query(qid, flags, name, qtype, qclass, pos + 4)


def reply(query_bytes: bytes, query: Query, rcode: int, answers: bytes = b"", count: int = 0, *, authority: bytes = b"", ns_count: int = 0) -> bytes:
    """Dựng câu trả lời: cùng ID, chép nguyên câu hỏi, cờ QR=1, giữ RD của máy hỏi, RA=1."""
    flags = QR | (query.flags & RD) | RA | rcode
    return HEADER.pack(query.id, flags, 1, count, ns_count, 0) + query_bytes[HEADER.size : query.end] + answers + authority


def error_reply(data: bytes, rcode: int) -> bytes | None:
    """Câu trả lời lỗi cho gói không đọc được câu hỏi; không có cả phần đầu thì không trả lời được (bỏ qua)."""
    if len(data) < HEADER.size:
        return None
    qid, flags = struct.unpack_from("!HH", data)
    return HEADER.pack(qid, QR | (flags & RD) | RA | rcode, 0, 0, 0, 0)


Decide = Callable[[Query, bytes], bytes | None]
#: Trả về tên an toàn để trả lời bằng CNAME (SafeSearch, D4), hoặc None.
Rewrite = Callable[[Query], str | None]


def candidate_ports(tries: int = 50) -> list[int]:
    """Các cổng để thử mở cả UDP lẫn TCP cùng số. Không xin hệ điều hành (cổng 0): Windows cấp cổng liền nhau từ 49152 trở lên,
    còn Hyper-V và WSL giữ riêng từng dải hàng trăm cổng ở đó, nên thử lại vẫn rơi vào cùng một dải bị cấm."""
    return random.sample(range(20000, 49152), tries)


class DnsProxy:
    def __init__(self, upstreams: list[tuple[str, int]], *, host: str = "127.0.0.1", port: int = 53, decide: Decide | None = None,
                 rewrite: Rewrite | None = None, timeout: float = UPSTREAM_TIMEOUT, probe_timeout: float = PROBE_TIMEOUT) -> None:
        if not upstreams:
            raise ValueError("Cần ít nhất một máy DNS thượng nguồn.")
        self.upstreams = upstreams
        self.host, self.port = host, port
        self.decide = decide
        self.rewrite = rewrite
        self.timeout = timeout
        self.probe_timeout = probe_timeout
        #: Chỉ đếm, không ghi tên miền: đủ cho số đo M4 mà không giữ dữ liệu về trẻ.
        self.stats = {"queries": 0, "answered_locally": 0, "rewritten": 0, "forwarded": 0, "failed": 0}
        self._udp: asyncio.DatagramTransport | None = None
        self._udp_sock: socket.socket | None = None
        self._tcp: asyncio.AbstractServer | None = None
        self._stopping = False
        self._repair_lock = asyncio.Lock()
        self._repair_task: asyncio.Future | None = None
        self._watchdog: asyncio.Future | None = None

    # ---- bật, tắt ----------------------------------------------------------------------------------

    async def _open_udp(self) -> None:
        """Ổ cắm do proxy tự tạo (không để asyncio tạo) để tắt lỗi 10054 giả và để còn đóng thẳng được khi cần mở lại."""
        loop = asyncio.get_running_loop()
        sock = socket.socket(socket.AF_INET6 if ":" in self.host else socket.AF_INET, socket.SOCK_DGRAM)
        try:
            disable_udp_connreset(sock)
            sock.bind((self.host, self.port))
            sock.setblocking(False)
            self._udp, _ = await loop.create_datagram_endpoint(lambda: _UdpServer(self), sock=sock)
        except BaseException:
            sock.close()
            raise
        self._udp_sock = sock
        self.port = sock.getsockname()[1]  # cổng 0 trong test: lấy cổng hệ điều hành cấp

    def _close_udp(self) -> None:
        """Đóng ổ cắm UDP cho chắc: asyncio đóng hỏng khi ổ cắm đang có lỗi (nhật ký: ngoại lệ ngay lúc đóng, cổng không được nhả)."""
        transport, sock, self._udp, self._udp_sock = self._udp, self._udp_sock, None, None
        if transport is not None:
            with contextlib.suppress(Exception):
                transport.abort()
        if sock is not None:
            with contextlib.suppress(OSError):
                sock.close()

    async def start(self) -> None:
        if self.port != 0:
            await self._open_udp()
            self._tcp = await asyncio.start_server(self._serve_tcp, self.host, self.port)
            return
        for port in candidate_ports():  # cổng 0: test và công cụ đo
            try:
                self._tcp = await asyncio.start_server(self._serve_tcp, self.host, port)
            except OSError:
                continue
            self.port = port
            try:
                await self._open_udp()
                return
            except OSError:
                self._tcp.close()
                await self._tcp.wait_closed()
                self.port = 0
        raise OSError("Không tìm được cổng trống cho cả UDP và TCP.")

    async def stop(self) -> None:
        self._stopping = True
        for task in (self._watchdog, self._repair_task):
            if task is not None and not task.done():
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
        self._close_udp()
        if self._tcp is not None:
            self._tcp.close()
            await self._tcp.wait_closed()
            self._tcp = None

    # ---- tự hồi phục -------------------------------------------------------------------------------
    # Lỗi đã gặp trên máy thật: ổ cắm UDP ở 127.0.0.1 ngừng nhận gói (TCP và ::1 vẫn tốt) nên mọi tên miền đều không phân giải được,
    # trình duyệt không vào được trang nào. Gốc: asyncio (Proactor, Python 3.12) gặp lỗi khi nhận một gói thì chỉ gọi `error_received`
    # rồi không đặt lại lần nhận kế tiếp. Nên: có lỗi thì kiểm, điếc thì mở lại ổ cắm; thêm một người gác kiểm định kỳ cho trường
    # hợp điếc mà không có lỗi nào báo; mở lại vẫn không cứu được thì báo để agent trả DNS về như cũ.

    async def _healthy(self) -> bool:
        """Hỏi chính mình bằng UDP y như một máy hỏi thật: ổ cắm điếc thì không có trả lời."""
        name = b"".join(bytes([len(part)]) + part.encode() for part in HEALTH_NAME.split(".")) + b"\0"
        probe = HEADER.pack(secrets.randbelow(0x10000), RD, 1, 0, 0, 0) + name + struct.pack("!HH", 1, 1)
        try:
            response = await self._ask_udp((self.host, self.port), probe, self.probe_timeout)
        except (OSError, asyncio.TimeoutError):
            return False
        return response[:2] == probe[:2]

    async def healthy(self) -> bool:
        return await self._healthy()

    async def _repair(self) -> bool:
        """True nếu ổ cắm UDP đang nghe tốt; False nếu vừa phải mở lại."""
        async with self._repair_lock:
            if self._stopping or await self._healthy():
                return True
            log.warning("DNS proxy: ổ cắm UDP %s:%s không trả lời, mở lại.", self.host, self.port)
            self._close_udp()
            for attempt in range(5):  # hệ điều hành cần chút thời gian để nhả cổng cũ
                await asyncio.sleep(0.1 * (attempt + 1))
                try:
                    await self._open_udp()
                    break
                except OSError as error:
                    log.warning("DNS proxy: chưa mở lại được ổ cắm UDP (%s).", error)
            return False

    def verify_soon(self) -> None:
        """Vừa có lỗi UDP: kiểm xem ổ cắm còn nghe không (không chặn vòng nhận gói). Đang kiểm dở thì thôi."""
        if self._stopping or (self._repair_task is not None and not self._repair_task.done()):
            return
        self._repair_task = asyncio.ensure_future(self._repair())

    def start_watchdog(self, *, interval: float = WATCHDOG_INTERVAL, on_unhealthy: Callable[[], None] | None = None) -> None:
        self._watchdog = asyncio.ensure_future(self._watch(interval, on_unhealthy))

    async def _watch(self, interval: float, on_unhealthy: Callable[[], None] | None) -> None:
        failures, delay = 0, interval
        while not self._stopping:
            await asyncio.sleep(delay)
            if await self._repair():
                failures, delay = 0, interval
                continue
            failures, delay = failures + 1, min(interval, WATCHDOG_RETRY)
            if failures >= WATCHDOG_MAX_FAILURES:
                log.error("DNS proxy %s:%s vẫn không trả lời sau %d lần mở lại.", self.host, self.port, failures)
                if on_unhealthy is not None:
                    try:
                        on_unhealthy()
                    except Exception:  # noqa: BLE001 - người gác không được chết vì việc báo lỗi
                        log.exception("DNS proxy: việc xử lý khi hỏng cũng bị lỗi.")
                return

    # ---- trả lời một truy vấn ----------------------------------------------------------------------

    async def answer(self, data: bytes, *, tcp: bool = False) -> bytes | None:
        query = parse_query(data)
        if query is not None and query.name == HEALTH_NAME:  # tự kiểm: không tính, không hỏi thượng nguồn
            return reply(data, query, NXDOMAIN)
        self.stats["queries"] += 1
        if query is None:
            return error_reply(data, FORMERR)
        if self.decide is not None:
            local = self.decide(query, data)
            if local is not None:
                self.stats["answered_locally"] += 1
                return local
        target = self.rewrite(query) if self.rewrite is not None else None
        if target is not None:
            self.stats["rewritten"] += 1
            return await self._rewritten(data, query, target)
        for upstream in self.upstreams:
            try:
                response = await (self._ask_tcp(upstream, data) if tcp else self._ask_udp(upstream, data))
            except (OSError, asyncio.TimeoutError, asyncio.IncompleteReadError):
                continue
            if len(response) >= 2 and response[:2] == data[:2]:  # đúng ID: không nhận câu trả lời lạc của truy vấn khác
                self.stats["forwarded"] += 1
                return response
        self.stats["failed"] += 1
        return reply(data, query, SERVFAIL)

    async def _rewritten(self, data: bytes, query: Query, target: str) -> bytes:
        """CNAME sang `target`; câu hỏi A/AAAA thì kèm địa chỉ của `target` hỏi từ thượng nguồn; loại khác thì "không có dữ liệu"."""
        from . import safesearch

        if query.qtype not in (safesearch.TYPE_A, safesearch.TYPE_AAAA):
            return safesearch.nodata(data, query)
        lookup = HEADER.pack(secrets.randbelow(0x10000), RD, 1, 0, 0, 0) + safesearch.encode_name(target) + struct.pack("!HH", query.qtype, 1)
        for upstream in self.upstreams:
            try:
                answer = await self._ask_udp(upstream, lookup)
            except (OSError, asyncio.TimeoutError):
                continue
            if answer[:2] == lookup[:2]:
                return safesearch.build_answer(data, query, target, answer)
        self.stats["failed"] += 1
        return reply(data, query, SERVFAIL)

    async def _ask_udp(self, upstream: tuple[str, int], data: bytes, timeout: float | None = None) -> bytes:
        loop = asyncio.get_running_loop()
        done: asyncio.Future[bytes] = loop.create_future()
        transport, _ = await loop.create_datagram_endpoint(lambda: _UdpClient(done), remote_addr=upstream)
        try:
            transport.sendto(data)
            return await asyncio.wait_for(done, timeout or self.timeout)
        finally:
            transport.close()

    async def _ask_tcp(self, upstream: tuple[str, int], data: bytes) -> bytes:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(*upstream), self.timeout)
        try:
            writer.write(struct.pack("!H", len(data)) + data)
            await writer.drain()
            (length,) = struct.unpack("!H", await asyncio.wait_for(reader.readexactly(2), self.timeout))
            return await asyncio.wait_for(reader.readexactly(length), self.timeout)
        finally:
            writer.close()

    async def _serve_tcp(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """DNS qua TCP: mỗi gói có 2 byte độ dài phía trước. Một kết nối có thể hỏi nhiều lần."""
        try:
            while True:
                head = await asyncio.wait_for(reader.readexactly(2), TCP_TIMEOUT)
                (length,) = struct.unpack("!H", head)
                data = await asyncio.wait_for(reader.readexactly(length), TCP_TIMEOUT)
                response = await self.answer(data, tcp=True)
                if response is None:
                    return
                writer.write(struct.pack("!H", len(response)) + response)
                await writer.drain()
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError):
            pass
        finally:
            writer.close()


class _UdpServer(asyncio.DatagramProtocol):
    def __init__(self, proxy: DnsProxy) -> None:
        self.proxy = proxy
        self.transport: asyncio.DatagramTransport | None = None

    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self.transport = transport  # type: ignore[assignment]

    def datagram_received(self, data: bytes, addr: tuple) -> None:
        asyncio.ensure_future(self._reply(data, addr))

    async def _reply(self, data: bytes, addr: tuple) -> None:
        response = await self.proxy.answer(data)
        if response is not None and self.transport is not None:
            self.transport.sendto(response, addr)

    def error_received(self, exc: Exception) -> None:
        # Lỗi ICMP của gói trước (máy hỏi đã đóng cổng) cũng đi qua đây, nên chưa vội mở lại: kiểm trước. Ghi mức cảnh báo để lần sau
        # còn biết lỗi gì đã làm ổ cắm điếc.
        log.warning("DNS proxy: lỗi UDP %r", exc)
        self.proxy.verify_soon()


class _UdpClient(asyncio.DatagramProtocol):
    def __init__(self, done: asyncio.Future) -> None:
        self.done = done

    def datagram_received(self, data: bytes, _addr: tuple) -> None:
        if not self.done.done():
            self.done.set_result(data)

    def error_received(self, exc: Exception) -> None:
        if not self.done.done():
            self.done.set_exception(exc)

