"""/audit: nhật ký "ai đã làm gì". Phụ huynh xem được toàn bộ nhật ký của trẻ mình; trẻ xem được những lần phụ huynh đụng tới dữ liệu của mình."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import to_iso
from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, AuditEntry, Device
from ..schemas import AuditOut, Page, ParentAuditOut

router = APIRouter(prefix="/audit", tags=["audit"])


def _out(e: AuditEntry) -> AuditOut:
    return AuditOut(id=e.id, at=to_iso(e.at) or "", actor=e.actor, child_id=e.child_id, action=e.action, detail=e.detail)


@router.get("", response_model=Page[ParentAuditOut])
def list_audit(
    child_id: str = Query(alias="childId"),
    actor: str | None = Query(None, pattern="^(parent|child|system)$"),
    days: int = Query(30, ge=1, le=365),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> Page[ParentAuditOut]:
    child = owned_child(db, account, child_id)
    # Mở nhật ký cũng là một lần xem dữ liệu của trẻ: ghi lại (và dòng này hiện ngay đầu danh sách).
    audit.record(db, ctx.clock, actor="parent", child_id=child.id, action="Xem nhật ký truy cập", dedupe=True)
    since = ctx.clock.db_now() - timedelta(days=days)
    query = select(AuditEntry).where(AuditEntry.child_id == child.id, AuditEntry.at >= since)
    if actor:
        query = query.where(AuditEntry.actor == actor)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(AuditEntry.id.desc()).limit(page_size).offset((page - 1) * page_size))
    items = [ParentAuditOut(**_out(e).model_dump(), ip=e.ip) for e in rows]
    return Page[ParentAuditOut](items=items, page=page, page_size=page_size, total=total)


@router.get("/views", response_model=Page[AuditOut])
def parent_views(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100, alias="pageSize"),
    device: Device = Depends(active_device),
    db: Session = Depends(get_db),
) -> Page[AuditOut]:
    """Trẻ xem: những lần phụ huynh xem hoặc thay đổi dữ liệu của mình (Màn hình minh bạch)."""
    query = select(AuditEntry).where(AuditEntry.child_id == device.child_id, AuditEntry.actor == "parent")
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(AuditEntry.id.desc()).limit(page_size).offset((page - 1) * page_size))
    return Page[AuditOut](items=[_out(e) for e in rows], page=page, page_size=page_size, total=total)
