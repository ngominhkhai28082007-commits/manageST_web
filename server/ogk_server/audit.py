"""Ghi nhật ký kiểm toán. Điểm quan trọng nhất là ghi cả việc phụ huynh XEM dữ liệu của trẻ (Quy định 4)."""

from __future__ import annotations

from contextvars import ContextVar
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .clock import Clock
from .models import AuditEntry

#: IP của yêu cầu HTTP đang xử lý. `ClientIpMiddleware` đặt giá trị này, nên hơn 20 chỗ gọi `record` không phải truyền IP.
current_ip: ContextVar[str | None] = ContextVar("current_ip", default=None)


class ClientIpMiddleware:
    """Ghi IP người gọi vào `current_ip` suốt thời gian xử lý yêu cầu (sau reverse proxy thì đó là IP của proxy)."""

    def __init__(self, app) -> None:  # noqa: ANN001
        self.app = app

    async def __call__(self, scope, receive, send) -> None:  # noqa: ANN001
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        client = scope.get("client")
        token = current_ip.set(client[0] if client else None)
        try:
            await self.app(scope, receive, send)
        finally:
            current_ip.reset(token)


#: Dòng nhật ký khi agent báo giờ máy bị đổi (F1.5). Ngoài phụ huynh, trẻ cũng thấy dòng này ở Màn hình minh bạch (Quy định 4).
CLOCK_CHANGED = "Giờ máy bị đổi"

#: Cùng một lượt xem lặp lại trong ngần này giây (tải lại trang, đổi tab...) chỉ ghi một lần.
VIEW_DEDUPE_SECONDS = 60


def record(
    db: Session,
    clock: Clock,
    *,
    actor: str,
    child_id: str | None,
    action: str,
    detail: str = "—",
    dedupe: bool = False,
    from_child_device: bool = False,
) -> AuditEntry | None:
    now = clock.db_now()
    if dedupe:
        last = db.scalars(
            select(AuditEntry).where(AuditEntry.child_id == child_id).order_by(AuditEntry.id.desc()).limit(1)
        ).first()
        if (
            last is not None
            and last.actor == actor
            and last.action == action
            and last.detail == detail
            and now - last.at < timedelta(seconds=VIEW_DEDUPE_SECONDS)
        ):
            return None
    # Chỉ ghi IP cho việc của phụ huynh: không thu thêm địa chỉ mạng của máy trẻ (dữ liệu tối thiểu, Quy định 4).
    # Phụ huynh thao tác ngay trên máy trẻ (`from_child_device`) thì IP đó là của máy trẻ, nên cũng không ghi.
    ip = current_ip.get() if actor == "parent" and not from_child_device else None
    entry = AuditEntry(at=now, actor=actor, child_id=child_id, action=action, detail=detail, ip=ip)
    db.add(entry)
    db.flush()
    return entry
