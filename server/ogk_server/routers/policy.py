"""/policy: phụ huynh xem và sửa chính sách; agent tải chính sách của mình (có ETag để khỏi tải lại khi chưa đổi)."""

from __future__ import annotations

import base64

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from .. import audit, categories, integrity
from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, Child, Device, Policy
from ..schemas import BonusIn, CommandOut, PolicyIn
from ..services import commands as command_service
from ..services import devices as device_service
from ..services import policy as policy_service

router = APIRouter(prefix="/policy", tags=["policy"])


def _view(ctx: AppContext, policy: Policy) -> dict:
    today = ctx.clock.today()
    return {
        **policy.data,
        "version": policy.version,
        "bonusToday": policy_service.bonus_for(policy, today),
        "quotaToday": policy_service.quota_on(policy, today),
    }


@router.get("/agent", response_model=None)
def agent_policy(
    request: Request,
    response: Response,
    device: Device = Depends(active_device),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> Response | dict:
    """Agent tải chính sách của trẻ mình quản lý. Gửi If-None-Match với số bản đang giữ: chưa đổi thì trả 304, nhẹ hơn nhiều.
    Mỗi bản có `signature` (HMAC-SHA256 bằng khóa riêng của máy, đề F4.3): agent từ chối bản không khớp.
    Kèm bảng phân loại tên miền (đề F2.4) nằm trong phần được ký, để agent xếp nhóm đúng như máy chủ và web."""
    policy = policy_service.ensure(db, device.child)
    etag = f'"{policy.version}"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers={"ETag": etag})
    response.headers["ETag"] = etag
    view = {**_view(ctx, policy), "domainCategories": categories.table()}
    return {**view, "signature": integrity.sign(integrity.device_key(ctx.settings.secret_key, device.id), view)}


@router.get("/agent/key")
def agent_policy_key(device: Device = Depends(active_device), ctx: AppContext = Depends(get_ctx)) -> dict:
    """Khóa để agent kiểm chữ ký chính sách khi đọc lại sổ tay. Chỉ chính máy đó lấy được (token thiết bị)."""
    key = integrity.device_key(ctx.settings.secret_key, device.id)
    return {"policyKey": base64.b64encode(key).decode("ascii")}


@router.get("/{child_id}")
def get_policy(
    child_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> dict:
    child = owned_child(db, account, child_id)
    return _view(ctx, policy_service.ensure(db, child))


@router.put("/{child_id}")
def put_policy(
    child_id: str,
    body: PolicyIn,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> dict:
    """Lưu chính sách. Có thay đổi thì: tăng số bản, ghi nhật ký từng thay đổi, và gửi lệnh "policy" xuống máy trẻ."""
    child = owned_child(db, account, child_id)
    policy = policy_service.ensure(db, child)
    new = policy_service.keep_learned_hashes(policy.data, body.model_dump(by_alias=True, exclude_none=True))
    if new == policy.data:
        return _view(ctx, policy)
    old = policy.data
    policy_service.audit_changes(db, ctx.clock, child, old, new)
    policy_service.replace_data(policy, new)
    device_service.send_to_child(db, ctx, child.id, "policy", {"version": policy.version})
    return _view(ctx, policy)


@router.post("/{child_id}/bonus", response_model=CommandOut, status_code=status.HTTP_201_CREATED)
def grant_bonus(
    child_id: str,
    body: BonusIn,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> CommandOut:
    """Cho thêm giờ hôm nay. Giờ chỉ được cộng khi máy trẻ áp dụng lệnh (đúng như bản thử trên giao diện)."""
    child: Child = owned_child(db, account, child_id)
    if device_service.primary_device(db, child.id) is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Cần có máy đang hoạt động mới cho thêm giờ được.")
    # Mọi máy của trẻ đều được cộng; trả về lệnh của máy đầu tiên để giao diện theo dõi.
    command = device_service.send_to_child(db, ctx, child.id, "grant-time", {"minutes": body.minutes})[0]
    audit.record(
        db, ctx.clock, actor="parent", child_id=child.id, action="Cộng giờ", detail=f"+{body.minutes} phút cho {child.name}"
    )
    return command_service.to_out(command)
