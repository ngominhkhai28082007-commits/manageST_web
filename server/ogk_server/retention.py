"""Tự xóa dữ liệu quá hạn (mặc định 90 ngày): sự kiện sử dụng, nhiệm vụ đã xong, yêu cầu, lệnh, bản ghi "xóa dữ liệu" và nhật ký truy cập.
Việc dọn được ghi vào nhật ký để trẻ cũng thấy. Một hạn chung cho mọi thứ, đúng như màn Chính sách công bố ("lưu 90 ngày")."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, time, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import audit
from .context import AppContext
from .db import session_scope
from .models import AuditEntry, Child, Command, Deletion, Mission, Request, UsageEvent

log = logging.getLogger(__name__)

PURGE_INTERVAL_SECONDS = 3600


def purge_expired(db: Session, ctx: AppContext) -> int:
    """Xóa dữ liệu cũ hơn hạn lưu. Trả về số dòng đã xóa. Mỗi trẻ có sự kiện bị xóa được ghi một dòng nhật ký (dòng này mới nên còn)."""
    cutoff = ctx.clock.today() - timedelta(days=ctx.settings.retention_days)
    victims = db.execute(
        select(UsageEvent.child_id, func.count()).where(UsageEvent.local_date < cutoff).group_by(UsageEvent.child_id)
    ).all()
    total = 0
    for child_id, count in victims:
        if db.get(Child, child_id) is not None:
            audit.record(
                db,
                ctx.clock,
                actor="system",
                child_id=child_id,
                action="Xóa dữ liệu cũ",
                detail=f"Dữ liệu quá {ctx.settings.retention_days} ngày",
            )
        total += count
    if victims:
        db.execute(delete(UsageEvent).where(UsageEvent.local_date < cutoff))
    # Nhiệm vụ đã xong hay đã hủy cũng là dữ liệu của trẻ: quá hạn lưu thì xóa như số phút.
    old = datetime.combine(cutoff, time.min)
    total += db.execute(delete(Mission).where(Mission.status.in_(("approved", "cancelled")), Mission.created_at < old)).rowcount or 0
    # Yêu cầu của trẻ, lệnh xuống máy và nhật ký: quá hạn thì xóa, kể cả yêu cầu hay lệnh còn dở (quá 90 ngày thì đã vô nghĩa).
    for model, column in ((Request, Request.created_at), (Command, Command.created_at), (Deletion, Deletion.started_at), (AuditEntry, AuditEntry.at)):
        total += db.execute(delete(model).where(column < old)).rowcount or 0
    return total


async def purge_loop(ctx: AppContext) -> None:
    """Chạy nền: dọn một lần lúc khởi động, rồi mỗi giờ một lần. Lỗi một lần dọn không làm sập máy chủ."""
    while True:
        try:
            for db in session_scope(ctx.session_factory):
                removed = purge_expired(db, ctx)
                if removed:
                    log.info("retention: đã xóa %s dòng dữ liệu quá hạn", removed)
        except Exception:  # noqa: BLE001
            log.exception("retention: lần dọn dữ liệu lỗi")
        await asyncio.sleep(PURGE_INTERVAL_SECONDS)
