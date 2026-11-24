"""Proxy HTTP/HTTPS cục bộ (đề F2, điểm cộng: "proxy HTTP/HTTPS cục bộ lọc theo đường dẫn").

Trình duyệt được đặt dùng proxy 127.0.0.1:8899 thì mọi trang web đi qua đây:

- **http://** (không mã hóa): proxy đọc được dòng yêu cầu, nên chặn được theo **đường dẫn** (vd `youtube.com/shorts`) lẫn tên miền.
- **https://**: trình duyệt chỉ nói `CONNECT tên-miền:443` rồi mã hóa phần còn lại, nên proxy chỉ chặn được theo **tên miền**.

Cố ý **không giải mã HTTPS** (không cài chứng chỉ gốc giả lên máy trẻ để đọc trộm): làm vậy là đọc được mật khẩu, tin nhắn, nội dung mọi trang,
vượt xa những gì trẻ được báo là bị thu thập (Quy định 4), và chứng chỉ gốc giả là một lỗ hổng cho cả máy. Proxy cũng không ghi đường dẫn nào:
chặn thì chỉ ghi sự kiện "bị chặn" theo tên miền, giống DNS proxy.

Thư viện chuẩn, asyncio, không thêm phụ thuộc. Mỗi kết nối một yêu cầu (`Connection: close`) cho gọn: chậm hơn chút với http:// nhưng
không phải tự phân tích độ dài thân phản hồi.
"""

from __future__ import annotations

import asyncio
import contextlib
import html
import logging
from collections.abc import Awaitable, Callable
from urllib.parse import urlsplit

log = logging.getLogger("ogk_agent")

DEFAULT_PORT = 8899
#: Phần đầu yêu cầu lớn hơn chừng này là bất thường: từ chối thay vì đọc mãi.
MAX_HEAD = 64 * 1024
CONNECT_TIMEOUT = 10.0
#: Bỏ khi chuyển tiếp: chỉ dành cho proxy, hoặc buộc giữ kết nối mà proxy này không giữ.
HOP_HEADERS = {"proxy-connection", "proxy-authorization", "connection", "keep-alive"}

#: (tên miền, đường dẫn hoặc None với HTTPS) -> lý do chặn, hoặc None nếu cho qua.
Decide = Callable[[str, "str | None"], "str | None"]
Connect = Callable[[str, int], Awaitable[tuple[asyncio.StreamReader, asyncio.StreamWriter]]]


async def _open(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    # Happy eyeballs: máy có địa chỉ IPv6 mà mạng không đi được IPv6 thì thử IPv4 sau 0,25 giây, không treo tới hết thời gian chờ.
    return await asyncio.wait_for(asyncio.open_connection(host, port, happy_eyeballs_delay=0.25), CONNECT_TIMEOUT)


def path_blocked(host: str, path: str, rules: list[str] | tuple[str, ...]) -> str | None:
    """Quy tắc "tên-miền/đường-dẫn" khớp khi tên miền trùng hoặc là tên miền con, và đường dẫn bắt đầu bằng phần đường dẫn của quy tắc
    theo ranh giới "/" (quy tắc `/shorts` chặn `/shorts` và `/shorts/abc`, không chặn `/shortsfan`)."""
    host = host.lower().rstrip(".")
    for rule in rules:
        rule_host, _, rest = rule.partition("/")
        prefix = "/" + rest
        if (host == rule_host or host.endswith("." + rule_host)) and (path == prefix or path.startswith(prefix + "/") or path.startswith(prefix + "?")):
            return rule
    return None


def _blocked_page(host: str, reason: str) -> bytes:
    body = (
        "<!doctype html><meta charset=utf-8><title>Giờ Xanh đã chặn trang này</title>"
        "<body style=\"font-family:Segoe UI,sans-serif;max-width:520px;margin:80px auto;padding:0 16px;color:#0E2433\">"
        f"<h1 style=\"font-size:22px\">Giờ Xanh đã chặn trang này</h1><p>{html.escape(host)}</p><p>{html.escape(reason)}</p>"
        "<p style=\"color:#5B6B79\">Bạn có thể xin bố mẹ mở trang này từ biểu tượng Giờ Xanh ở góc màn hình.</p></body>"
    ).encode("utf-8")
    head = f"HTTP/1.1 403 Forbidden\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: {len(body)}\r\nConnection: close\r\n\r\n"
    return head.encode("latin-1") + body


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        with contextlib.suppress(Exception):
            writer.close()


class HttpProxy:
    def __init__(self, decide: Decide, *, host: str = "127.0.0.1", port: int = DEFAULT_PORT, connect: Connect = _open) -> None:
        self.decide = decide
        self.host = host
        self.port = port
        self._connect = connect
        self._server: asyncio.Server | None = None

    async def start(self) -> None:
        self._server = await asyncio.start_server(self._handle, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]  # cổng 0 (test): lấy cổng hệ điều hành cấp

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = await reader.readuntil(b"\r\n\r\n")
        except (asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
            writer.close()
            return
        try:
            if len(head) > MAX_HEAD:
                raise ValueError("phần đầu quá lớn")
            lines = head.decode("latin-1").split("\r\n")
            method, target, version = lines[0].split(" ", 2)
            if method.upper() == "CONNECT":
                await self._tunnel(target, reader, writer)
            else:
                await self._forward(method, target, version, lines[1:], reader, writer)
        except ValueError:
            writer.write(b"HTTP/1.1 400 Bad Request\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            with contextlib.suppress(Exception):
                await writer.drain()
                writer.close()

    async def _tunnel(self, target: str, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """HTTPS: chỉ biết tên miền. Chặn thì trả 403 (trình duyệt báo "không kết nối được qua proxy"), không thì nối thẳng hai đầu."""
        host, _, port = target.rpartition(":")
        if not host or not port.isdigit():
            raise ValueError(target)
        host = host.strip("[]")
        reason = self.decide(host, None)
        if reason is not None:
            writer.write(_blocked_page(host, reason))
            await writer.drain()
            writer.close()
            return
        try:
            up_reader, up_writer = await self._connect(host, int(port))
        except (OSError, asyncio.TimeoutError):
            writer.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            await writer.drain()
            writer.close()
            return
        writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
        await writer.drain()
        await asyncio.gather(_pipe(reader, up_writer), _pipe(up_reader, writer))

    async def _forward(self, method: str, target: str, version: str, headers: list[str], reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        """http://: xét cả đường dẫn, rồi chuyển tiếp yêu cầu dạng thường (`GET /đường-dẫn`) tới máy chủ trang web."""
        url = urlsplit(target)
        if url.scheme != "http" or not url.hostname:
            raise ValueError(target)  # proxy chỉ nhận dạng đầy đủ "http://tên-miền/..."
        path = url.path or "/"
        reason = self.decide(url.hostname, path)
        if reason is not None:
            writer.write(_blocked_page(url.hostname, reason))
            await writer.drain()
            writer.close()
            return
        try:
            up_reader, up_writer = await self._connect(url.hostname, url.port or 80)
        except (OSError, asyncio.TimeoutError):
            writer.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            await writer.drain()
            writer.close()
            return
        kept = [h for h in headers if h and h.split(":", 1)[0].strip().lower() not in HOP_HEADERS]
        origin = path + (f"?{url.query}" if url.query else "")
        up_writer.write("\r\n".join([f"{method} {origin} {version}", *kept, "Connection: close", "", ""]).encode("latin-1"))
        await up_writer.drain()
        await asyncio.gather(_pipe(reader, up_writer), _pipe(up_reader, writer))
