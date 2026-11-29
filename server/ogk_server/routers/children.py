"""/children và /devices: danh sách trẻ và máy, sửa thông tin, thu hồi, gỡ, và "Xóa toàn bộ dữ liệu"."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .. import audit
from ..context import AppContext
from ..deps import current_account, get_ctx, get_db, owned_child, owned_device
from ..models import Account, Child, Deletion, Device, Mission, Policy, Request, UsageEvent
from ..schemas import ChildIn, ChildOut, CommandOut, DeviceOut
from ..services import commands as command_service
from ..services import devices as device_service
from ..services import policy as policy_service

router = APIRouter(tags=["children"])


def _child_out(child: Child) -> ChildOut:
    return ChildOut(id=child.id, name=child.name, birth_year=child.birth_year)


@router.get("/children", response_model=list[ChildOut])
def list_children(account: Account = Depends(current_account), db: Session = Depends(get_db)) -> list[ChildOut]:
    children = db.scalars(select(Child).where(Child.account_id == account.id).order_by(Child.created_at, Child.id))
    return [_child_out(c) for c in children]


@router.post("/children", response_model=ChildOut, status_code=status.HTTP_201_CREATED)
def create_child(
    body: ChildIn, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> ChildOut:
    child = Child(account_id=account.id, name=body.name, birth_year=body.birth_year, created_at=ctx.clock.db_now())
    db.add(child)
    db.flush()
    policy_service.ensure(db, child)
    return _child_out(child)


@router.patch("/children/{child_id}", response_model=ChildOut)
def update_child(
    child_id: str,
    body: ChildIn,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> ChildOut:
    child = owned_child(db, account, child_id)
    if body.birth_year > ctx.clock.today().year:
        raise HTTPException(422, "Năm sinh không được ở tương lai.")
    if (child.name, child.birth_year) != (body.name, body.birth_year):
        audit.record(
            db,
            ctx.clock,
            actor="parent",
            child_id=child.id,
            action="Sửa thông tin trẻ",
            detail=f"{child.name} → {body.name} · sinh năm {body.birth_year}",
        )
        child.name, child.birth_year = body.name, body.birth_year
    return _child_out(child)


@router.get("/devices", response_model=list[DeviceOut])
def list_devices(
    child_id: str | None = Query(None, alias="childId"),
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> list[DeviceOut]:
    query = select(Device).join(Child).where(Child.account_id == account.id).order_by(Device.created_at, Device.id)
    if child_id:
        query = query.where(Device.child_id == child_id)
    return [device_service.to_out(ctx, d) for d in db.scalars(query)]


@router.post("/devices/{device_id}/revoke", response_model=DeviceOut)
def revoke_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> DeviceOut:
    """Phụ huynh tự thu hồi đồng thuận: máy ngừng ghi ngay."""
    device = owned_device(db, account, device_id)
    if device.status not in device_service.ACTIVE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này không đang hoạt động nên không thu hồi được.")
    device_service.revoke(db, ctx, device, actor="parent")
    return device_service.to_out(ctx, device)


#: "Tạm nghỉ của phụ huynh" kéo dài chừng này phút (đề F4: "tạm dừng kiểm soát 2 giờ, có ghi log").
PAUSE_MINUTES = 120

#: Lệnh khẩn của phụ huynh (đề F4.2, mục 4.3 gạch 3) và tạm nghỉ: tên lệnh, dòng nhật ký trẻ sẽ thấy, nội dung lệnh.
_URGENT = {
    "lock": ("lock-now", "Khóa máy ngay", None),
    "unlock": ("unlock", "Mở khóa máy", None),
    "pause": ("pause", "Tạm nghỉ kiểm soát 2 giờ", {"minutes": PAUSE_MINUTES}),
    "resume": ("resume", "Kết thúc tạm nghỉ", None),
}


def _urgent(db: Session, ctx: AppContext, account: Account, device_id: str, which: str) -> CommandOut:
    device = owned_device(db, account, device_id)
    if device.status not in device_service.ACTIVE:
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này không đang được quản lý nên không gửi lệnh được.")
    kind, action, payload = _URGENT[which]
    # Tạo lệnh là rung chuông ngay: agent đang kết nối sẽ đồng bộ trong khoảng một giây, không chờ heartbeat 60 giây.
    command = command_service.create(db, ctx, device, kind, payload)
    audit.record(db, ctx.clock, actor="parent", child_id=device.child_id, action=action, detail=device.name)
    return command_service.to_out(command)


@router.post("/devices/{device_id}/lock", response_model=CommandOut, status_code=status.HTTP_201_CREATED)
def lock_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> CommandOut:
    """"Khóa ngay": máy khóa cho tới khi phụ huynh mở khóa. Trẻ thấy lý do trên máy và thấy việc này trong nhật ký."""
    return _urgent(db, ctx, account, device_id, "lock")


@router.post("/devices/{device_id}/unlock", response_model=CommandOut, status_code=status.HTTP_201_CREATED)
def unlock_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> CommandOut:
    """"Mở khóa": bỏ lệnh khóa của phụ huynh. Hết quota hay đang giờ ngủ thì máy vẫn khóa theo chính sách."""
    return _urgent(db, ctx, account, device_id, "unlock")


@router.post("/devices/{device_id}/pause", response_model=CommandOut, status_code=status.HTTP_201_CREATED)
def pause_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> CommandOut:
    """"Tạm nghỉ 2 giờ": máy không tính giới hạn thời gian (quota, giờ khóa, ngân sách nhóm) trong 2 giờ. Ứng dụng và trang web bị chặn
    hẳn vẫn bị chặn; thời gian dùng vẫn được ghi. Trẻ thấy trên Tray và trong nhật ký."""
    return _urgent(db, ctx, account, device_id, "pause")


@router.post("/devices/{device_id}/resume", response_model=CommandOut, status_code=status.HTTP_201_CREATED)
def resume_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> CommandOut:
    """Kết thúc tạm nghỉ sớm: máy quay lại tính giới hạn ngay."""
    return _urgent(db, ctx, account, device_id, "resume")


@router.delete("/devices/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_device(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> None:
    """Gỡ hẳn một thiết bị khỏi tài khoản. Dữ liệu đã ghi vẫn thuộc về trẻ cho tới khi xóa hoặc quá hạn."""
    device = owned_device(db, account, device_id)
    child_id, name = device.child_id, device.name
    device_service.stop_managing(db, ctx, device, status_after="uninstalled")
    audit.record(db, ctx.clock, actor="parent", child_id=child_id, action="Gỡ thiết bị", detail=name)
    db.flush()
    db.delete(device)


@router.delete("/children/{child_id}/data")
def delete_child_data(
    child_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> dict:
    """"Xóa toàn bộ dữ liệu": máy chủ xóa ngay; máy trẻ xóa khi nhận lệnh (máy ngoại tuyến thì lệnh nằm chờ).

    Giữ lại: quota, lịch tuần, danh sách ứng dụng và tên miền, nhật ký truy cập. Trẻ thấy việc xóa này trong nhật ký."""
    child = owned_child(db, account, child_id)
    now = ctx.clock.db_now()
    db.execute(delete(UsageEvent).where(UsageEvent.child_id == child.id))
    db.execute(delete(Request).where(Request.child_id == child.id))
    db.execute(delete(Mission).where(Mission.child_id == child.id))
    policy = db.get(Policy, child.id)
    if policy is not None:
        policy.bonus_minutes = 0
        policy.bonus_date = None
    # Mọi máy đang được quản lý đều phải xóa bản trên máy. Bản ghi xóa theo dõi lệnh của máy đầu tiên.
    commands = device_service.send_to_child(db, ctx, child.id, "delete-data")
    command = commands[0] if commands else None
    deletion = Deletion(child_id=child.id, started_at=now, server_done_at=now, command_id=command.id if command else None)
    db.add(deletion)
    audit.record(db, ctx.clock, actor="parent", child_id=child.id, action="Xóa toàn bộ dữ liệu", detail=child.name)
    db.flush()
    return {"deletionId": deletion.id, "serverDone": True, "commandId": command.id if command else None}
