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
    #: Có chặn thật không: Tray dựa vào đây để nói với trẻ "bản này chưa khóa máy thật".
    enforcing = False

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


class TrayActions(LogOnlyActions):
    """Lát 4: agent (có thể là dịch vụ ở session 0) không khóa được màn hình hay đóng cửa sổ của trẻ, nên chỉ ghi lại "cần làm gì".
    Lệnh này đi về Tray trong phản hồi của mỗi lần Tray gửi mẫu (5 giây một lần), và Tray làm trong phiên của trẻ (`WindowsActions`).
    Không có Tray thì không ai chặn, nhưng khi đó agent cũng tự dừng (F5.9): không bao giờ có chuyện theo dõi mà không thấy biểu tượng."""

    enforcing = True

    def __init__(self) -> None:
        super().__init__()
        self.order: dict = {"state": "allow"}

    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None:
        super().apply(decision, app, disguised=disguised)
        self.order = {
            "state": decision.state, "scope": decision.scope, "reason": decision.reason, "cause": decision.cause,
            "app": app, "disguised": disguised,
        }

    def release(self) -> None:
        super().release()
        self.order = {"state": "allow", "release": True}
