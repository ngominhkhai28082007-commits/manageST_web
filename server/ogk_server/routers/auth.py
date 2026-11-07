"""/auth: đăng ký, đăng nhập, Google (giả lập), quên mật khẩu bằng mã xác minh."""

from __future__ import annotations

import re
from datetime import timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..context import AppContext
from ..deps import current_account, get_ctx, get_db
from ..models import Account, OtpCode
from ..schemas import (
    AccountOut,
    ForgotIn,
    GoogleIn,
    LoginIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    VerifyOtpIn,
)
from ..security import hash_password, make_access_token, new_six_digits, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_OTP_ATTEMPTS = 5
RESET_TOKEN_MINUTES = 10


def _out(account: Account) -> AccountOut:
    return AccountOut(
        id=account.id,
        username=account.username,
        display_name=account.display_name,
        phone=account.phone,
        google_email=account.google_email,
    )


def _token(ctx: AppContext, account: Account, *, created: bool = False) -> TokenOut:
    token = make_access_token(ctx.settings.secret_key, account.id, account.token_epoch, ctx.clock.now(), ctx.settings.token_hours)
    return TokenOut(token=token, account=_out(account), created=created)


def find_account(db: Session, ident: str) -> Account | None:
    """Tìm theo tên đăng nhập, số điện thoại (bỏ dấu cách) hoặc email Google."""
    value = ident.strip().lower()
    if not value:
        return None
    digits = re.sub(r"\D", "", value)
    conditions = [func.lower(Account.username) == value, func.lower(Account.google_email) == value]
    if digits:
        conditions.append(Account.phone == digits)
    return db.scalars(select(Account).where(or_(*conditions))).first()


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
    if db.scalars(select(Account).where(func.lower(Account.username) == body.username.lower())).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Tên đăng nhập đã được dùng.")
    if db.scalars(select(Account).where(Account.phone == body.phone)).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "Số điện thoại đã được dùng.")
    account = Account(
        phone=body.phone,
        username=body.username,
        password_hash=hash_password(body.password),
        display_name=body.username,
        created_at=ctx.clock.db_now(),
    )
    db.add(account)
    db.flush()
    return _token(ctx, account, created=True)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
    key = body.id.strip().lower()
    if ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Đăng nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
    account = find_account(db, body.id)
    if account is None or not verify_password(body.password, account.password_hash):
        ctx.login_failures.hit(key)
        # Một câu duy nhất cho cả "không có tài khoản" và "sai mật khẩu" để không lộ ai có tài khoản.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Thông tin đăng nhập không đúng.")
    ctx.login_failures.reset(key)
    return _token(ctx, account)


@router.post("/google", response_model=TokenOut)
def google(body: GoogleIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
    """Đăng nhập bằng Google. Bản thật phải kiểm tra id_token do Google ký; bản này tin email gửi lên (chỉ để thử)."""
    account = db.scalars(select(Account).where(func.lower(Account.google_email) == body.email)).first()
    if account is not None:
        return _token(ctx, account)
    if not body.create:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chưa có tài khoản nào dùng email này.")
    account = Account(
        username=body.email,
        google_email=body.email,
        display_name=body.email.split("@")[0],
        created_at=ctx.clock.db_now(),
    )
    db.add(account)
    db.flush()
    return _token(ctx, account, created=True)


@router.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot(body: ForgotIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> dict:
    """Luôn trả cùng một kết quả dù có tài khoản hay không (không lộ ai có tài khoản). Tài khoản Google không có mật khẩu."""
    result: dict = {"message": "Nếu thông tin khớp một tài khoản, mã xác minh đã được gửi tới số điện thoại đã đăng ký."}
    account = find_account(db, body.id)
    if account is None or account.password_hash is None:
        return result
    code = new_six_digits()
    db.add(
        OtpCode(
            account_id=account.id,
            code_hash=hash_password(code),
            expires_at=ctx.clock.db_now() + timedelta(minutes=ctx.settings.otp_minutes),
        )
    )
    # TODO thật: gửi SMS tới account.phone. Chế độ phát triển trả mã về luôn để thử được mà không cần cổng SMS.
    if ctx.settings.dev_mode:
        result["devCode"] = code
    return result


@router.post("/password/verify")
def verify_otp(body: VerifyOtpIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> dict:
    account = find_account(db, body.id)
    otp = None
    if account is not None:
        otp = db.scalars(
            select(OtpCode).where(OtpCode.account_id == account.id, OtpCode.used.is_(False)).order_by(OtpCode.expires_at.desc())
        ).first()
    wrong = HTTPException(status.HTTP_400_BAD_REQUEST, "Mã xác minh không đúng hoặc đã hết hạn.")
    if account is None or otp is None or otp.expires_at < ctx.clock.db_now() or otp.attempts >= MAX_OTP_ATTEMPTS:
        raise wrong
    if not verify_password(body.code, otp.code_hash):
        otp.attempts += 1
        db.commit()  # giữ số lần sai dù yêu cầu này trả lỗi
        raise wrong
    otp.used = True
    reset = jwt.encode(
        {
            "sub": account.id,
            "purpose": "reset",
            "epoch": account.token_epoch,
            "exp": int((ctx.clock.now() + timedelta(minutes=RESET_TOKEN_MINUTES)).timestamp()),
        },
        ctx.settings.secret_key,
        algorithm="HS256",
    )
    return {"resetToken": reset}


@router.post("/password/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(body: ResetPasswordIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> None:
    invalid = HTTPException(status.HTTP_400_BAD_REQUEST, "Phiên đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.")
    try:
        payload = jwt.decode(body.reset_token, ctx.settings.secret_key, algorithms=["HS256"], options={"verify_exp": False, "verify_iat": False})
    except jwt.PyJWTError as exc:
        raise invalid from exc
    if payload.get("purpose") != "reset" or int(payload.get("exp", 0)) < int(ctx.clock.now().timestamp()):
        raise invalid
    account = db.get(Account, payload.get("sub"))
    if account is None or account.token_epoch != payload.get("epoch"):
        raise invalid
    account.password_hash = hash_password(body.password)
    # Tăng epoch: reset token dùng một lần, và mọi phiên đăng nhập cũ bị đăng xuất.
    account.token_epoch += 1


@router.get("/me", response_model=AccountOut)
def me(account: Account = Depends(current_account)) -> AccountOut:
    return _out(account)

