"""Kênh WebSocket để đẩy lệnh gấp xuống agent mà không phải chờ chu kỳ heartbeat 60 giây."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import WebSocket

log = logging.getLogger(__name__)


class ConnectionManager:
    """Mỗi thiết bị có tối đa một kết nối đang mở. Kết nối mới thay kết nối cũ."""

    def __init__(self) -> None:
        self._sockets: dict[str, WebSocket] = {}
        self._loop: asyncio.AbstractEventLoop | None = None
        #: Tin chưa gửi được (máy chưa kết nối) không giữ lại: lệnh vẫn nằm trong bảng commands và sẽ tới qua heartbeat.
        self._lock = asyncio.Lock()

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Nhớ vòng lặp sự kiện của máy chủ để các hàm đồng bộ (chạy trong luồng phụ) đẩy tin qua WebSocket được."""
        self._loop = loop

    def notify(self, device_id: str, message: dict[str, Any], delay: float = 0.3) -> None:
        """Báo cho agent có việc mới, gọi được từ mã đồng bộ. Hơi trễ một chút để giao dịch cơ sở dữ liệu kịp commit
        trước khi agent hỏi lại lệnh. Gửi không được thì thôi: lệnh vẫn nằm trong cơ sở dữ liệu, heartbeat sẽ mang tới."""
        loop = self._loop
        if loop is None or device_id not in self._sockets:
            return
        loop.call_soon_threadsafe(loop.call_later, delay, lambda: asyncio.ensure_future(self.push(device_id, message)))

    def is_connected(self, device_id: str) -> bool:
        return device_id in self._sockets

    async def connect(self, device_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            old = self._sockets.get(device_id)
            self._sockets[device_id] = websocket
        if old is not None:
            try:
                await old.close(code=1000)
            except Exception:  # noqa: BLE001 - kết nối cũ có thể đã chết
                log.debug("close old socket failed", exc_info=True)

    async def disconnect(self, device_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            if self._sockets.get(device_id) is websocket:
                del self._sockets[device_id]

    async def push(self, device_id: str, message: dict[str, Any]) -> bool:
        """Gửi một tin tới máy nếu đang kết nối. Trả True nếu gửi được."""
        socket = self._sockets.get(device_id)
        if socket is None:
            return False
        try:
            await socket.send_json(message)
            return True
        except Exception:  # noqa: BLE001 - kết nối đứt giữa chừng
            await self.disconnect(device_id, socket)
            return False
