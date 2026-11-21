"""/requests: yêu cầu của trẻ (xin giờ, xin mở ứng dụng, xin mở trang web, thu hồi đồng thuận) và quyết định của phụ huynh.

Điểm quan trọng nhất (Quy định 4): yêu cầu THU HỒI ĐỒNG THUẬN chỉ có đường "xác nhận". Không có đường nào để phụ huynh từ chối."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import to_iso
from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, Child, Device, Request
from ..schemas import ApproveIn, Page, RejectIn, RequestIn, RequestOut
from ..services import commands as command_service
from ..services import devices as device_service
from ..services import event_log
from ..services import policy as policy_service

router = APIRouter(prefix="/requests", tags=["requests"])

HANDLED = ("approved", "rejected", "cancelled", "confirmed")


def to_out(r: Request) -> RequestOut:
    return RequestOut(
        id=r.id,
        child_id=r.child_id,
        device_id=r.device_id or "",
        kind=r.kind,
        created_at=to_iso(r.created_at) or "",
        minutes=r.minutes,
        app_id=r.app_id,
        domain=r.domain,
        reason=r.reason,
        note=r.note,
        status=r.status,
        decided_at=to_iso(r.decided_at),
        granted_minutes=r.granted_minutes,
        parent_message=r.parent_message,
        command_id=r.command_id,
    )


def _describe(r: Request, app_name: str) -> str:
    if r.kind == "time":
        return f"+{r.minutes} phút · {r.reason}" if r.reason else f"+{r.minutes} phút"
    if r.kind == "app":
        return f"{app_name} · {r.minutes} phút"
    if r.kind == "site":
        return r.domain or "—"
    return "Thu hồi đồng thuận"


def _app_name(db: Session, device: Device, app_id: str | None) -> str:
    policy = policy_service.ensure(db, device.child)
    return next((a["name"] for a in policy.data["apps"] if a["id"] == app_id), "ứng dụng")


# ---- phía máy của trẻ -------------------------------------------------------------------


@router.post("", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def create(
    body: RequestIn, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> RequestOut:
    child = device.child
    same = select(Request).where(Request.device_id == device.id, Request.status == "pending")
    if body.kind == "time" and db.scalars(same.where(Request.kind == "time")).first():
        # Đang có yêu cầu xin giờ chờ thì chưa gửi thêm được: trẻ có nút "Hủy yêu cầu".
        raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời.")
    if body.kind == "app":
        policy = policy_service.ensure(db, child)
        if not any(a["id"] == body.app_id for a in policy.data["apps"]):
            raise HTTPException(422, "Không có ứng dụng này trong danh sách.")
        if db.scalars(same.where(Request.kind == "app", Request.app_id == body.app_id)).first():
            raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đã xin mở ứng dụng này rồi, đang chờ bố mẹ trả lời.")
    if body.kind == "site" and db.scalars(same.where(Request.kind == "site", Request.domain == body.domain)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đã xin mở trang này rồi, đang chờ bố mẹ trả lời.")
    if body.kind == "revoke" and db.scalars(same.where(Request.kind == "revoke")).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Bạn đã gửi yêu cầu thu hồi, đang chờ bố mẹ xác nhận.")

    request = Request(
        child_id=child.id,
        device_id=device.id,
        kind=body.kind,
        created_at=ctx.clock.db_now(),
        minutes=body.minutes,
        app_id=body.app_id,
        domain=body.domain,
        reason=body.reason,
        note=body.note,
    )
    db.add(request)
    db.flush()
    if body.kind != "revoke":  # thu hồi đồng thuận là quyền của trẻ, không phải xin vượt quy tắc
        event_log.record(
            db, ctx, device, type="unlock_request", subject=event_log.subject_of(body.kind, body.app_id, body.domain),
            duration_sec=(body.minutes or 0) * 60, key=request.id,
        )
    titles = {
        "time": "Gửi yêu cầu xin thêm giờ",
        "app": "Gửi yêu cầu xin mở ứng dụng",
        "site": "Gửi yêu cầu xin mở trang web",
        "revoke": "Gửi yêu cầu thu hồi đồng thuận",
    }
    detail = device.name if body.kind == "revoke" else _describe(request, _app_name(db, device, body.app_id))
    audit.record(db, ctx.clock, actor="child", child_id=child.id, action=titles[body.kind], detail=detail)
    return to_out(request)


@router.get("/mine", response_model=list[RequestOut])
def mine(device: Device = Depends(active_device), db: Session = Depends(get_db)) -> list[RequestOut]:
    rows = db.scalars(select(Request).where(Request.device_id == device.id).order_by(Request.created_at.desc(), Request.id.desc()).limit(50))
    return [to_out(r) for r in rows]


@router.post("/{request_id}/cancel", response_model=RequestOut)
def cancel(
    request_id: str, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> RequestOut:
    request = db.get(Request, request_id)
    if request is None or request.device_id != device.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy yêu cầu này.")
    if request.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Yêu cầu này đã được xử lý, không hủy được nữa.")
    request.status = "cancelled"
    request.decided_at = ctx.clock.db_now()
    audit.record(
        db, ctx.clock, actor="child", child_id=request.child_id, action="Hủy yêu cầu", detail=_describe(request, _app_name(db, device, request.app_id))
    )
    return to_out(request)


# ---- phía phụ huynh ---------------------------------------------------------------------


@router.get("", response_model=Page[RequestOut])
def list_requests(
    child_id: str | None = Query(None, alias="childId"),
    state: str = Query("pending", pattern="^(pending|handled)$"),
    kind: str | None = Query(None, pattern="^(time|app|site|revoke)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100, alias="pageSize"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
) -> Page[RequestOut]:
    """Danh sách yêu cầu của mọi trẻ (hoặc một trẻ). Đang chờ: thu hồi đồng thuận lên đầu, rồi mới nhất trước."""
    if child_id:
        owned_child(db, account, child_id)
    base = select(Request).join(Child, Child.id == Request.child_id).where(Child.account_id == account.id)
    if child_id:
        base = base.where(Request.child_id == child_id)
    if kind:
        base = base.where(Request.kind == kind)
    base = base.where(Request.status == "pending") if state == "pending" else base.where(Request.status.in_(HANDLED))
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    if state == "pending":
        order = (Request.kind != "revoke", Request.created_at.desc(), Request.id.desc())
    else:
        order = (func.coalesce(Request.decided_at, Request.created_at).desc(), Request.id.desc())
    rows = db.scalars(base.order_by(*order).limit(page_size).offset((page - 1) * page_size))
    return Page[RequestOut](items=[to_out(r) for r in rows], page=page, page_size=page_size, total=total)


def _pending_owned(db: Session, account: Account, request_id: str) -> tuple[Request, Device | None]:
    request = db.get(Request, request_id)
    child = db.get(Child, request.child_id) if request else None
    if request is None or child is None or child.account_id != account.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy yêu cầu này.")
    if request.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Yêu cầu này đã được xử lý rồi.")
    return request, (db.get(Device, request.device_id) if request.device_id else None)


@router.post("/{request_id}/approve", response_model=RequestOut)
def approve(
    request_id: str,
    body: ApproveIn,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> RequestOut:
    request, device = _pending_owned(db, account, request_id)
    if request.kind == "revoke":
        raise HTTPException(status.HTTP_409_CONFLICT, "Yêu cầu thu hồi đồng thuận chỉ có thể xác nhận, không duyệt như yêu cầu khác.")
    if device is None or device.status not in device_service.ACTIVE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này đã gỡ app hoặc đã thu hồi đồng thuận nên không gửi lệnh được.")
    minutes = body.minutes if body.minutes is not None else request.minutes
    if request.kind in ("time", "app") and not minutes:
        raise HTTPException(422, "Cần số phút cho phép.")

    kind = {"time": "grant-time", "app": "open-app", "site": "open-site"}[request.kind]
    payload: dict = {}
    if request.kind != "site":
        payload["minutes"] = minutes
    if request.app_id:
        payload["appId"] = request.app_id
    if request.domain:
        payload["domain"] = request.domain
    command = command_service.create(db, ctx, device, kind, payload, request_id=request.id)

    request.status = "approved"
    request.decided_at = ctx.clock.db_now()
    request.command_id = command.id
    if request.kind == "time":
        request.granted_minutes = minutes
    if body.message:
        request.parent_message = body.message
    child_name = device.child.name
    detail = {
        "time": f"+{minutes} phút cho {child_name}",
        "app": f"Mở {_app_name(db, device, request.app_id)} {minutes} phút",
        "site": f"Mở {request.domain}",
    }[request.kind]
    audit.record(db, ctx.clock, actor="parent", child_id=request.child_id, action="Duyệt yêu cầu", detail=detail)
    return to_out(request)


@router.post("/{request_id}/reject", response_model=RequestOut)
def reject(
    request_id: str,
    body: RejectIn,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> RequestOut:
    request, device = _pending_owned(db, account, request_id)
    if request.kind == "revoke":
        # Quy định 4: phụ huynh không có quyền từ chối yêu cầu thu hồi đồng thuận.
        raise HTTPException(status.HTTP_409_CONFLICT, "Không thể từ chối yêu cầu thu hồi đồng thuận. Bạn chỉ có thể xác nhận.")
    request.status = "rejected"
    request.decided_at = ctx.clock.db_now()
    if body.message:
        request.parent_message = body.message
    name = _app_name(db, device, request.app_id) if device else "ứng dụng"
    audit.record(db, ctx.clock, actor="parent", child_id=request.child_id, action="Từ chối yêu cầu", detail=_describe(request, name))
    return to_out(request)


@router.post("/{request_id}/confirm-revoke", response_model=RequestOut)
def confirm_revoke(
    request_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> RequestOut:
    request, device = _pending_owned(db, account, request_id)
    if request.kind != "revoke":
        raise HTTPException(status.HTTP_409_CONFLICT, "Đây không phải yêu cầu thu hồi đồng thuận.")
    if device is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này không còn trong danh sách.")
    device_service.revoke(db, ctx, device, actor="parent", request=request)
    return to_out(request)
