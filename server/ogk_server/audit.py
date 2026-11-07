"""Ghi nhật ký kiểm toán. Điểm quan trọng nhất là ghi cả việc phụ huynh XEM dữ liệu của trẻ (Quy định 4)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .clock import Clock
from .models import AuditEntry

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
    entry = AuditEntry(at=now, actor=actor, child_id=child_id, action=action, detail=detail)
    db.add(entry)
    db.flush()
    return entry
