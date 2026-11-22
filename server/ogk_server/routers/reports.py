"""/reports và /transparency. Cả hai gọi CÙNG MỘT hàm build_dashboard, nên Màn hình minh bạch của trẻ
không thể khác dashboard của phụ huynh (Quy định 4). Phụ huynh xem báo cáo thì được ghi vào nhật ký."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from .. import audit
from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, Device
from ..services import reports as report_service

router = APIRouter(tags=["reports"])


@router.get("/reports/{child_id}")
def report(
    child_id: str,
    range_days: int = Query(7, alias="range"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> dict:
    child = owned_child(db, account, child_id)
    days = 30 if range_days == 30 else 7
    # Ghi nhật ký TRƯỚC khi trả dữ liệu: không có cách nào xem báo cáo mà không để lại dấu vết cho trẻ thấy.
    audit.record(
        db, ctx.clock, actor="parent", child_id=child.id, action="Xem báo cáo", detail=f"{child.name} · {days} ngày", dedupe=True
    )
    dashboard = report_service.build_dashboard(db, ctx, child)
    dashboard["comparison"] = report_service.period_comparison(db, ctx, child, days)
    dashboard["rangeDays"] = days
    return dashboard


@router.post("/reports/{child_id}/export", status_code=status.HTTP_204_NO_CONTENT)
def export_report(
    child_id: str,
    range_days: int = Query(7, alias="range"),
    file_format: Literal["csv", "pdf"] = Query("csv", alias="format"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> None:
    """Phụ huynh tải báo cáo về máy (đề F3.6). Tệp do trình duyệt dựng từ đúng số liệu đang xem; máy chủ chỉ ghi lại việc dữ liệu của
    trẻ rời khỏi ứng dụng, để trẻ thấy trong Màn hình minh bạch (Quy định 4)."""
    child = owned_child(db, account, child_id)
    days = 30 if range_days == 30 else 7
    audit.record(db, ctx.clock, actor="parent", child_id=child.id, action="Xuất báo cáo", detail=f"{child.name} · {days} ngày · {file_format.upper()}")


@router.get("/transparency")
def transparency(device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> dict:
    """Màn hình minh bạch: đúng những gì phụ huynh thấy về trẻ này, lấy từ cùng một nguồn."""
    dashboard = report_service.build_dashboard(db, ctx, device.child)
    dashboard["comparison"] = report_service.period_comparison(db, ctx, device.child, 7)
    dashboard["rangeDays"] = 7
    return dashboard
