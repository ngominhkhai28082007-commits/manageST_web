"""Việc agent làm sau khi đã quyết định. Lát 1 chưa chặn thật: chỉ ghi nhật ký "đáng lẽ sẽ làm gì".

Chặn thật (khóa máy, đóng ứng dụng) là một lớp `Actions` khác, làm ở lát 3 sau khi đã thử kỹ, để lỗi lúc phát triển không khóa nhầm máy."""

from __future__ import annotations

import logging
from typing import Protocol

from .policy import Decision

log = logging.getLogger("ogk_agent")


class Actions(Protocol):
    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None:
        """`app`: tên tệp chương trình đang mở. `disguised`: mã băm cho thấy đó là một ứng dụng khác đã đổi tên (F2.1)."""
        ...

    def release(self) -> None:
        """Gỡ mọi chặn đang có. Gọi khi máy ngừng được quản lý (thu hồi, gỡ): chặn nhầm một máy đã thu hồi là sai nặng."""
        ...


class LogOnlyActions:
    def __init__(self) -> None:
        self._last: tuple | None = None

    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None:
        key = (decision.state, decision.scope, decision.reason)
        if key == self._last:
            return  # chỉ ghi khi quyết định đổi, không ghi lại ở mỗi lần lấy mẫu
        self._last = key
        if decision.state == "block":
            what = "khóa máy" if decision.scope == "device" else f"chặn ứng dụng {app}"
            log.warning("[chưa chặn thật] Đáng lẽ sẽ %s. Lý do: %s", what, decision.reason)
        elif decision.state == "remind":
            log.info("[nhắc] %s", decision.reason)
        else:
            log.info("[ổn] Được dùng, còn %s phút hôm nay.", decision.remaining_minutes)

    def release(self) -> None:
        self._last = None
