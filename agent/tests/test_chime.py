"""Kênh chuông WebSocket: nhận chuông thì báo thức dậy, và dừng agent không để lại tác vụ nào sót lỗi."""

from __future__ import annotations

import asyncio

from websockets.asyncio.server import ServerConnection, serve

from ogk_agent.chime import listen


async def test_a_ring_wakes_the_sync_loop() -> None:
    async def handler(connection: ServerConnection) -> None:
        await connection.send('{"type":"commands"}')
        await connection.wait_closed()

    async with serve(handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        wake, stop = asyncio.Event(), asyncio.Event()
        bell = asyncio.create_task(listen(f"http://127.0.0.1:{port}", "ogk_tok", wake, stop))
        await asyncio.wait_for(wake.wait(), timeout=5)
        stop.set()
        await asyncio.wait_for(bell, timeout=5)


async def test_stopping_the_agent_leaves_no_child_task_behind() -> None:
    """Agent dừng (bị hủy) khi kênh đang nối, như lúc thu hồi: hai tác vụ con (nghe chuông, chờ lệnh dừng) phải được hủy và thu hồi.
    Để sót thì máy chủ đóng kênh sau đó (mã 1011) làm tác vụ nghe lỗi mà không ai đọc, nhật ký đầy "Task exception was never retrieved"."""
    connected = asyncio.Event()

    async def handler(connection: ServerConnection) -> None:
        connected.set()
        await connection.wait_closed()

    async with serve(handler, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        bell = asyncio.create_task(listen(f"http://127.0.0.1:{port}", "ogk_tok", asyncio.Event(), asyncio.Event()))
        await asyncio.wait_for(connected.wait(), timeout=5)
        await asyncio.sleep(0.1)  # để hai tác vụ con kịp bắt đầu chờ
        bell.cancel()  # đúng cách Agent.run dừng kênh chuông
        await asyncio.gather(bell, return_exceptions=True)
        await asyncio.sleep(0.05)
        leftovers = [
            task.get_coro().__qualname__
            for task in asyncio.all_tasks()
            if task is not asyncio.current_task() and task.get_coro().__qualname__ in ("_ring_on_messages", "Event.wait")
        ]
    assert leftovers == []
