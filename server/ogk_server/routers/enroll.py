"""/enroll: ghép nối thiết bị của trẻ. Cả hai bên phải đồng ý: phụ huynh tạo mã, trẻ nhập mã rồi tự đồng ý.
Chỉ khi trẻ đồng ý thiết bị mới nhận được token và bắt đầu được ghi dữ liệu (Quy định 4)."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import aware, to_iso
from ..content import COLLECTED_FOR_CHILD, NOT_COLLECTED_FOR_CHILD, POLICY_VERSION
from ..context import AppContext
from ..deps import ACTIVE, current_account, get_ctx, get_db, owned_device
from ..models import Account, Child, Device, Pairing
from ..schemas import AccessOut, ClaimIn, ClaimOut, ConsentIn, ConsentOut, EnrollStartIn, PairingOut, RefreshIn
from ..security import DEVICE_REFRESH_PREFIX, hash_secret, make_device_access_token, new_claim_token, new_device_token, new_pairing_code
from ..services import policy as policy_service

router = APIRouter(prefix="/enroll", tags=["enroll"])


def _fresh_code(db: Session) -> str:
    """Mã 8 ký tự chưa có pairing nào đang dùng (để một mã chỉ ứng với một máy)."""
    while True:
        code = new_pairing_code()
        if db.scalars(select(Pairing).where(Pairing.code == code, Pairing.state.in_(("waiting", "code-entered")))).first() is None:
            return code


def _pairing_out(pairing: Pairing, child_id: str) -> PairingOut:
    return PairingOut(
        device_id=pairing.device_id, child_id=child_id, code=pairing.code, expires_at=to_iso(pairing.expires_at) or "", state=pairing.state
    )


@router.post("/start", response_model=PairingOut, status_code=status.HTTP_201_CREATED)
def start(
    body: EnrollStartIn, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> PairingOut:
    if not body.parent_agrees:
        raise HTTPException(422, "Phụ huynh cần đọc và đồng ý với Chính sách trước khi tạo mã.")
    now = ctx.clock.db_now()
    if body.child_id:
        child = db.get(Child, body.child_id)
        if child is None or child.account_id != account.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy trẻ này.")
    else:
        assert body.child_name and body.birth_year  # đã kiểm tra trong schema
        if body.birth_year > ctx.clock.today().year:
            raise HTTPException(422, "Năm sinh không được ở tương lai.")
        child = Child(account_id=account.id, name=body.child_name, birth_year=body.birth_year, created_at=now)
        db.add(child)
        db.flush()
    policy_service.ensure(db, child)
    device = Device(child_id=child.id, name=body.device_name, os=body.os, status="pending", parent_consent_at=now, created_at=now)
    db.add(device)
    db.flush()
    pairing = Pairing(
        device_id=device.id, code=_fresh_code(db), expires_at=now + timedelta(minutes=ctx.settings.pairing_minutes), state="waiting"
    )
    db.add(pairing)
    audit.record(db, ctx.clock, actor="parent", child_id=child.id, action="Đồng ý ghép nối", detail=device.name)
    db.flush()
    return _pairing_out(pairing, child.id)


@router.get("/{device_id}", response_model=PairingOut)
def status_of(device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db)) -> PairingOut:
    """Phụ huynh hỏi trạng thái ghép nối (giao diện hỏi lại định kỳ để đổi bước khi trẻ nhập mã hoặc đồng ý)."""
    device = owned_device(db, account, device_id)
    if device.pairing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Máy này không có mã ghép nối đang dùng.")
    return _pairing_out(device.pairing, device.child_id)


@router.post("/{device_id}/regenerate", response_model=PairingOut)
def regenerate(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> PairingOut:
    device = owned_device(db, account, device_id)
    if device.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này đã ghép nối xong.")
    pairing = device.pairing
    if pairing is None:
        pairing = Pairing(device_id=device.id, code="000000", expires_at=ctx.clock.db_now(), state="waiting")
        db.add(pairing)
    pairing.code = _fresh_code(db)
    pairing.expires_at = ctx.clock.db_now() + timedelta(minutes=ctx.settings.pairing_minutes)
    pairing.state = "waiting"
    pairing.attempts = 0
    pairing.claim_token_hash = None
    return _pairing_out(pairing, device.child_id)


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel(
    device_id: str, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)
) -> None:
    device = owned_device(db, account, device_id)
    if device.status != "pending":
        raise HTTPException(status.HTTP_409_CONFLICT, "Máy này đã ghép nối xong, hãy dùng thu hồi hoặc gỡ thiết bị.")
    audit.record(db, ctx.clock, actor="parent", child_id=device.child_id, action="Hủy ghép nối", detail=device.name)
    db.delete(device)


# ---- phía máy của trẻ (chưa có token, nên không cần đăng nhập) -------------------------


@router.post("/claim", response_model=ClaimOut)
def claim(body: ClaimIn, request: Request, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> ClaimOut:
    """Trẻ nhập mã 8 ký tự (agent gửi kèm dấu vân tay máy). Đúng thì nhận về nội dung đồng thuận để đọc, và một claim_token
    dùng cho bước đồng ý."""
    client = request.client.host if request.client else "unknown"
    if not ctx.claim_attempts.hit(client):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Nhập mã sai quá nhiều lần. Hãy thử lại sau một phút.")
    pairing = db.scalars(select(Pairing).where(Pairing.code == body.code, Pairing.state.in_(("waiting", "code-entered")))).first()
    if pairing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mã chưa đúng. Kiểm tra lại 8 ký tự.")
    if aware(pairing.expires_at) < ctx.clock.now():
        raise HTTPException(status.HTTP_410_GONE, "Mã đã hết hạn. Nhờ bố mẹ tạo mã mới.")
    claim_token = new_claim_token()
    pairing.state = "code-entered"
    pairing.claim_token_hash = hash_secret(claim_token)
    device = pairing.device
    device.fingerprint = body.device_fingerprint
    return ClaimOut(
        claim_token=claim_token,
        device_name=device.name,
        child_name=device.child.name,
        policy_version=POLICY_VERSION,
        collected=COLLECTED_FOR_CHILD,
        not_collected=NOT_COLLECTED_FOR_CHILD,
    )


@router.post("/consent", response_model=ConsentOut)
def consent(body: ConsentIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> ConsentOut:
    """Trẻ đồng ý hoặc không đồng ý. Chỉ khi đồng ý mới có cặp token của thiết bị (token làm mới trả đúng một lần)."""
    pairing = db.scalars(
        select(Pairing).where(Pairing.claim_token_hash == hash_secret(body.claim_token), Pairing.state == "code-entered")
    ).first()
    if pairing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Phiên ghép nối không hợp lệ. Hãy nhập lại mã.")
    if aware(pairing.expires_at) < ctx.clock.now():
        raise HTTPException(status.HTTP_410_GONE, "Mã đã hết hạn. Nhờ bố mẹ tạo mã mới.")
    device = pairing.device
    child = device.child
    if not body.agree:
        pairing.state = "child-declined"
        pairing.claim_token_hash = None
        audit.record(db, ctx.clock, actor="child", child_id=child.id, action="Không đồng ý ghép nối", detail=device.name)
        return ConsentOut(agreed=False)

    token = new_device_token()
    now = ctx.clock.db_now()
    device.token_hash = hash_secret(token)  # băm của token làm mới
    device.status = "online"
    device.last_seen = now
    device.child_consent_at = now
    device.consent_policy_version = POLICY_VERSION
    pairing.state = "child-agreed"
    pairing.claim_token_hash = None
    audit.record(db, ctx.clock, actor="child", child_id=child.id, action="Đồng ý ghép nối", detail=device.name)
    minutes = ctx.settings.device_access_minutes
    access = make_device_access_token(ctx.settings.secret_key, device.id, ctx.clock.now(), minutes)
    return ConsentOut(agreed=True, device_id=device.id, refresh_token=token, access_token=access, expires_in=minutes * 60)


@router.post("/refresh", response_model=AccessOut)
def refresh(body: RefreshIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> AccessOut:
    """Đổi token làm mới lấy token truy cập 15 phút (đề F5.4). Máy đã thu hồi hay đã gỡ thì 403 (agent ngừng ghi ngay);
    token lạ thì 401."""
    token = body.refresh_token
    device = (
        db.scalars(select(Device).where(Device.token_hash == hash_secret(token))).first() if token.startswith(DEVICE_REFRESH_PREFIX) else None
    )
    if device is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token làm mới không hợp lệ.")
    if device.fingerprint and body.device_fingerprint != device.fingerprint:
        # Token làm mới bị chép sang máy khác (hoặc sổ tay của máy khác): không cấp. Agent sẽ coi như chưa ghép nối.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token này thuộc về một máy khác.")
    if device.status not in ACTIVE:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Thiết bị này đã ngừng được quản lý (thu hồi đồng thuận hoặc đã gỡ). Hãy ngừng ghi dữ liệu."
        )
    minutes = ctx.settings.device_access_minutes
    return AccessOut(access_token=make_device_access_token(ctx.settings.secret_key, device.id, ctx.clock.now(), minutes), expires_in=minutes * 60)

