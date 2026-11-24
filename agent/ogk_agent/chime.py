"""Kênh "chuông" WebSocket: máy chủ có lệnh gấp thì reo chuông, agent lập tức đồng bộ thay vì chờ heartbeat 60 giây.

Chuông chỉ báo "có việc", không mang nội dung. Mọi dữ liệu và mọi xác nhận vẫn đi qua HTTPS có kiểm tra quyền như thường,
nên kênh này mất hay bị giả mạo cũng không làm sai chính sách. Mất kênh thì heartbeat vẫn đưa lệnh tới, chỉ chậm hơn."""

from __future__ import annotations

import asyncio
import logging
import ssl
from collections.abc import Awaitable, Callable

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import WebSocketException

from .aio import sleep_unless
from .api import ApiError, Unreachable, ws_url

log = logging.getLogger("ogk_agent")


async def _ring_on_messages(socket: ClientConnection, wake: asyncio.Event) -> None:
    async for message in socket:
        if message != "pong":
            wake.set()


async def listen(
    base_url: str, token: str | Callable[[], Awaitable[str]], wake: asyncio.Event, stop: asyncio.Event, *,
    ssl_context: ssl.SSLContext | None = None, retry_first: float = 3.0, retry_max: float = 60.0,
) -> None:
    """`token`: token truy cập, hoặc hàm lấy token truy cập còn hạn (`ServerClient.access_token`) để mỗi lần nối lại dùng token mới.
    Máy chủ chỉ kiểm token lúc nối, nên kênh đang mở không bị cắt khi token hết 15 phút.
    `ssl_context`: bối cảnh chỉ tin chứng chỉ đã ghim (`tls.context_for`), giống kênh HTTPS. Sai chứng chỉ thì bắt tay TLS hỏng
    trước khi gửi token."""
    delay = retry_first
    tls = {"ssl": ssl_context} if ssl_context is not None else {}
    while not stop.is_set():
        try:
            bearer = token if isinstance(token, str) else await token()
            async with connect(ws_url(base_url), additional_headers={"Authorization": f"Bearer {bearer}"}, open_timeout=10, **tls) as socket:
                delay = retry_first
                log.info("Đã nối kênh chuông với máy chủ.")
                receiver = asyncio.ensure_future(_ring_on_messages(socket, wake))
                stopper = asyncio.ensure_future(stop.wait())
                try:
                    await asyncio.wait({receiver, stopper}, return_when=asyncio.FIRST_COMPLETED)
                finally:
                    # Cả khi chính `listen` bị hủy (agent dừng) cũng phải hủy và thu hồi hai tác vụ con. Nếu không, máy chủ đóng kênh sau đó
                    # (thu hồi thì nó đóng với mã 1011) làm tác vụ nghe lỗi mà không ai lấy kết quả: nhật ký đầy "Task exception was never retrieved".
                    for task in (receiver, stopper):
                        task.cancel()
                    await asyncio.gather(receiver, stopper, return_exceptions=True)
                if receiver.done() and not receiver.cancelled() and receiver.exception() is not None:
                    receiver.result()  # kênh đứt bất thường: ném lỗi ra để thử nối lại
        except (OSError, WebSocketException, asyncio.TimeoutError, ApiError, Unreachable) as error:
            log.info("Kênh chuông đang ngắt (%s). Thử lại sau %.0f giây.", error, delay)
        if await sleep_unless(stop, delay):
            return
        delay = min(delay * 2, retry_max)
