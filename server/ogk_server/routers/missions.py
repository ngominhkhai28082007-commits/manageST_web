"""Nhiệm vụ có thưởng giờ (đề F1, điểm cộng): phụ huynh giao, trẻ báo "xong", phụ huynh duyệt thì được cộng giờ.

Vòng đời: open (đã giao) -> done (trẻ báo xong) -> approved (đã cộng giờ). Phụ huynh "trả lại" thì về open để trẻ làm tiếp; hủy thì
cancelled. Mọi bước đều có một dòng nhật ký nên trẻ thấy đúng những gì phụ huynh thấy (Quy định 4). Cộng giờ đi bằng lệnh grant-time
như duyệt yêu cầu xin giờ, nên agent áp dụng giống hệt và có sự kiện override_granted.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import to_iso
from ..context import AppContext
from ..deps import active_device, current_account, get_ctx, get_db, owned_child
from ..models import Account, Child, Device, Mission
from ..schemas import MissionIn, MissionOut
from ..services import commands as command_service
from ..services import devices as device_service

router = APIRouter(tags=["missions"])

#: Nhiệm vụ còn đang giao hoặc chờ duyệt tối đa cho một trẻ: đủ cho một ngày, không thành danh sách việc nhà dài vô tận.
MAX_OPEN = 10


def to_out(mission: Mission) -> MissionOut:
    return MissionOut(
        id=mission.id,
        child_id=mission.child_id,
        title=mission.title,
        minutes=mission.minutes,
        status=mission.status,
        created_at=to_iso(mission.created_at) or "",
        done_at=to_iso(mission.done_at),
        decided_at=to_iso(mission.decided_at),
    )


def _detail(mission: Mission) -> str:
    return f"{mission.title} · +{mission.minutes} phút"


def _owned(db: Session, account: Account, mission_id: str) -> Mission:
    mission = db.get(Mission, mission_id)
    if mission is None or db.get(Child, mission.child_id).account_id != account.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy nhiệm vụ này.")
    return mission


# ---- phía phụ huynh ---------------------------------------------------------------------


@router.post("/children/{child_id}/missions", response_model=MissionOut, status_code=status.HTTP_201_CREATED)
def assign(
    child_id: str, body: MissionIn, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> MissionOut:
    child = owned_child(db, account, child_id)
    waiting = db.scalars(select(Mission).where(Mission.child_id == child.id, Mission.status.in_(("open", "done")))).all()
    if len(waiting) >= MAX_OPEN:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{child.name} đang có {MAX_OPEN} nhiệm vụ chưa xong. Duyệt hoặc hủy bớt trước đã.")
    mission = Mission(child_id=child.id, title=body.title, minutes=body.minutes, created_at=ctx.clock.db_now())
    db.add(mission)
    db.flush()
    audit.record(db, ctx.clock, actor="parent", child_id=child.id, action="Giao nhiệm vụ", detail=_detail(mission))
    return to_out(mission)


@router.post("/missions/{mission_id}/approve", response_model=MissionOut)
def approve(
    mission_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> MissionOut:
    """Duyệt: cộng giờ thưởng qua lệnh grant-time tới máy đang hoạt động của trẻ."""
    mission = _owned(db, account, mission_id)
    if mission.status != "done":
        raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ duyệt được nhiệm vụ trẻ đã báo xong.")
    device = device_service.primary_device(db, mission.child_id)
    if device is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Trẻ chưa có máy nào đang được quản lý để cộng giờ.")
    command = command_service.create(db, ctx, device, "grant-time", {"minutes": mission.minutes})
    mission.status, mission.decided_at, mission.command_id = "approved", ctx.clock.db_now(), command.id
    audit.record(db, ctx.clock, actor="parent", child_id=mission.child_id, action="Duyệt nhiệm vụ", detail=_detail(mission))
    return to_out(mission)


@router.post("/missions/{mission_id}/return", response_model=MissionOut)
def send_back(
    mission_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> MissionOut:
    """Chưa xong hẳn: trả lại để trẻ làm tiếp. Không mất nhiệm vụ, không cộng giờ."""
    mission = _owned(db, account, mission_id)
    if mission.status != "done":
        raise HTTPException(status.HTTP_409_CONFLICT, "Chỉ trả lại được nhiệm vụ trẻ đã báo xong.")
    mission.status, mission.done_at = "open", None
    audit.record(db, ctx.clock, actor="parent", child_id=mission.child_id, action="Trả lại nhiệm vụ", detail=_detail(mission))
    return to_out(mission)


@router.delete("/missions/{mission_id}", response_model=MissionOut)
def cancel(
    mission_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> MissionOut:
    mission = _owned(db, account, mission_id)
    if mission.status not in ("open", "done"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Nhiệm vụ này đã xong, không hủy được nữa.")
    mission.status, mission.decided_at = "cancelled", ctx.clock.db_now()
    audit.record(db, ctx.clock, actor="parent", child_id=mission.child_id, action="Hủy nhiệm vụ", detail=_detail(mission))
    return to_out(mission)


# ---- phía máy của trẻ -------------------------------------------------------------------


@router.get("/missions/mine", response_model=list[MissionOut])
def mine(device: Device = Depends(active_device), db: Session = Depends(get_db)) -> list[MissionOut]:
    rows = db.scalars(
        select(Mission).where(Mission.child_id == device.child_id, Mission.status != "cancelled").order_by(Mission.created_at.desc(), Mission.id.desc()).limit(30)
    )
    return [to_out(m) for m in rows]


@router.post("/missions/{mission_id}/done", response_model=MissionOut)
def report_done(
    mission_id: str, device: Device = Depends(active_device), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> MissionOut:
    mission = db.get(Mission, mission_id)
    if mission is None or mission.child_id != device.child_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy nhiệm vụ này.")
    if mission.status != "open":
        raise HTTPException(status.HTTP_409_CONFLICT, "Nhiệm vụ này không còn chờ bạn làm nữa.")
    mission.status, mission.done_at = "done", ctx.clock.db_now()
    audit.record(db, ctx.clock, actor="child", child_id=mission.child_id, action="Báo xong nhiệm vụ", detail=_detail(mission))
    return to_out(mission)
