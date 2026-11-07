"""Hai hàm chờ nhỏ dùng chung cho các vòng lặp nền."""

from __future__ import annotations

import asyncio


async def sleep_unless(stop: asyncio.Event, seconds: float) -> bool:
    """Chờ `seconds` giây nhưng thức dậy ngay khi `stop` được bật. Trả về True nếu cần dừng."""
    try:
        await asyncio.wait_for(stop.wait(), timeout=seconds)
        return True
    except asyncio.TimeoutError:
        return False


async def wait_any(stop: asyncio.Event, wake: asyncio.Event, timeout: float) -> None:
    """Chờ tới khi hết giờ, có "chuông" báo (wake), hoặc cần dừng, cái nào tới trước. Chuông được bấm xong thì xóa để chờ lần sau."""
    waiting = {asyncio.ensure_future(stop.wait()), asyncio.ensure_future(wake.wait())}
    try:
        await asyncio.wait(waiting, timeout=timeout, return_when=asyncio.FIRST_COMPLETED)
    finally:
        for task in waiting:
            task.cancel()
    wake.clear()
