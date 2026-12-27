"""/auth: đăng ký, đăng nhập, Google (giả lập), quên mật khẩu bằng mã xác minh."""

from __future__ import annotations

import re
from datetime import timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from ..context import AppContext
from ..deps import current_account, get_ctx, get_db
from ..models import Account, OtpCode
from ..schemas import (
    AccountOut,
    DeleteAccountIn,
    ForgotIn,
    GoogleIn,
    LoginIn,
    RegisterIn,
    ResetPasswordIn,
    TokenOut,
    TotpCodeIn,
    TotpEnabledOut,
    TotpSetupOut,
    VerifyOtpIn,
)
from .. import backup_codes, sessions, totp
from ..security import hash_password, new_six_digits, verify_password
from ..services import accounts as account_service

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
        totp_enabled=account.totp_secret is not None,
        backup_codes_left=backup_codes.remaining(account),
        has_password=account.password_hash is not None,
    )


def _check_second_factor(db: Session, ctx: AppContext, account: Account, code: str) -> bool:
    """Mã 6 số còn hạn và chưa dùng, hoặc một mã dự phòng chưa dùng (mất điện thoại). Đúng thì ghi nhận đã dùng."""
    if backup_codes.looks_like(code):
        return backup_codes.use(db, ctx.settings.secret_key, account, code, ctx.clock.db_now())
    step = totp.match(account.totp_secret, code, ctx.clock.now(), account.totp_last_step)
    if step is None:
        return False
    account.totp_last_step = step
    return True


def _second_factor(db: Session, ctx: AppContext, account: Account, code: str | None, key: str) -> None:
    """Tài khoản đã bật xác thực hai bước (đề F5.1, điểm cộng) thì đúng mật khẩu thôi chưa đủ: cần thêm mã 6 số còn hạn, chưa dùng
    (hoặc một mã dự phòng). Thiếu mã thì báo để web hiện ô nhập mã (`code` cho máy đọc); sai mã tính vào bộ đếm 5 lần sai như sai mật khẩu."""
    if account.totp_secret is None:
        return
    if not code:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, {"code": "totp_required", "message": "Nhập mã 6 số trong ứng dụng xác thực trên điện thoại."})
    if not _check_second_factor(db, ctx, account, code):
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, {"code": "totp_wrong", "message": "Mã không đúng hoặc đã dùng rồi. Chờ mã 6 số mới, hoặc dùng một mã dự phòng chưa dùng."})


def confirm_parent_on_child_device(db: Session, ctx: AppContext, account: Account, password: str, totp_code: str | None) -> None:
    """Đúng là phụ huynh đang ngồi ở máy trẻ (đề F4.5): kiểm mật khẩu và mã hai bước, tối đa 5 lần sai trong 15 phút cho cả tài khoản.

    Bộ đếm tách khỏi bộ đếm đăng nhập: ai đó gõ bừa trên máy trẻ không khóa được phụ huynh ra khỏi trang của mình.
    Mọi lần sai trả 400, không trả 401 hay 403: agent hiểu hai mã đó là "token hỏng" và "máy đã ngừng được quản lý"."""
    if account.password_hash is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Tài khoản này đăng nhập bằng Google nên không có mật khẩu. Bố mẹ hãy gỡ máy này trong trang của bố mẹ, mục Chính sách.",
        )
    key = f"uninstall:{account.id}"
    if ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
    if not verify_password(password, account.password_hash):
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mật khẩu chưa đúng.")
    try:
        _second_factor(db, ctx, account, totp_code, key)
    except HTTPException as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, error.detail) from None
    ctx.login_failures.reset(key)


def _token(db: Session, ctx: AppContext, account: Account, response: Response, *, created: bool = False) -> TokenOut:
    """Mở phiên mới (đề F5.2): cookie HttpOnly cho web, kèm mã phiên trong thân cho công cụ gọi bằng Bearer."""
    token, csrf = sessions.start(db, ctx, account, response)
    return TokenOut(token=token, csrf_token=csrf, account=_out(account), created=created)


def find_account(db: Session, ident: str) -> Account | None:
    """Tìm theo tên đăng nhập, số điện thoại (bỏ dấu cách) hoặc email Google."""
    value = ident.strip().lower()
    if not value:
        return None
    digits = re.sub(r"\D", "", value)
    conditions = [func.lower(Account.username) == value, Account.google_email == value]  # email lưu chữ thường, mã hóa tất định (F5.5): so bằng trực tiếp
    if digits:
        conditions.append(Account.phone == digits)
    return db.scalars(select(Account).where(or_(*conditions))).first()


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, response: Response, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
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
    return _token(db, ctx, account, response, created=True)


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, response: Response, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
    key = body.id.strip().lower()
    if ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Đăng nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
    account = find_account(db, body.id)
    if account is None or not verify_password(body.password, account.password_hash):
        ctx.login_failures.hit(key)
        # Một câu duy nhất cho cả "không có tài khoản" và "sai mật khẩu" để không lộ ai có tài khoản.
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Thông tin đăng nhập không đúng.")
    _second_factor(db, ctx, account, body.totp_code, key)
    ctx.login_failures.reset(key)
    return _token(db, ctx, account, response)


@router.post("/google", response_model=TokenOut)
def google(body: GoogleIn, response: Response, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> TokenOut:
    """Đăng nhập bằng Google, giả lập: tin email gửi lên. Chưa kiểm id_token do Google ký thì chỉ được dùng ở chế độ phát triển,
    nếu không ai biết email của phụ huynh cũng vào được tài khoản."""
    if not ctx.settings.dev_mode:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Máy chủ này chưa hỗ trợ đăng nhập bằng Google. Hãy dùng số điện thoại hoặc tên đăng nhập và mật khẩu."
        )
    account = db.scalars(select(Account).where(Account.google_email == body.email)).first()
    if account is not None:
        key = body.email
        if ctx.login_failures.blocked(key):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Đăng nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
        _second_factor(db, ctx, account, body.totp_code, key)
        return _token(db, ctx, account, response)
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
    return _token(db, ctx, account, response, created=True)


@router.post("/password/forgot", status_code=status.HTTP_202_ACCEPTED)
def forgot(body: ForgotIn, db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> dict:
    """Luôn trả cùng một kết quả dù có tài khoản hay không (không lộ ai có tài khoản). Tài khoản Google không có mật khẩu."""
    result: dict = {"message": "Nếu thông tin khớp một tài khoản, mã xác minh đã được gửi tới số điện thoại đã đăng ký."}
    account = find_account(db, body.id)
    if account is None or account.password_hash is None:
        return result
    code = new_six_digits()
    # Chỉ mã mới nhất còn dùng được: mã cũ (có thể đã lộ, hoặc đã bị đoán vài lần) hết hiệu lực ngay.
    db.execute(update(OtpCode).where(OtpCode.account_id == account.id, OtpCode.used.is_(False)).values(used=True))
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
    # Số lần sai còn cộng dồn theo tài khoản (5 lần trong 15 phút): xin mã mới không cho thêm lượt đoán.
    key = f"otp:{account.id}" if account is not None else None
    if key is not None and ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Nhập sai mã quá nhiều lần. Hãy thử lại sau 15 phút.")
    if account is None or otp is None or otp.expires_at < ctx.clock.db_now() or otp.attempts >= MAX_OTP_ATTEMPTS:
        raise wrong
    if not verify_password(body.code, otp.code_hash):
        otp.attempts += 1
        ctx.login_failures.hit(key)
        db.commit()  # giữ số lần sai dù yêu cầu này trả lỗi
        raise wrong
    ctx.login_failures.reset(key)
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
    # Tăng epoch: reset token dùng một lần, và mọi phiên đăng nhập cũ bị đăng xuất (xóa luôn khỏi máy chủ).
    account.token_epoch += 1
    sessions.end_all(db, account)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> None:
    """Đăng xuất là hủy phiên phía máy chủ (đề F5.2): mã phiên cũ, dù có bị chép, cũng không dùng được nữa."""
    sessions.end(request, db, response)


@router.post("/account/delete", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    body: DeleteAccountIn,
    request: Request,
    response: Response,
    account: Account = Depends(current_account),
    db: Session = Depends(get_db),
    ctx: AppContext = Depends(get_ctx),
) -> None:
    """Xóa tài khoản và toàn bộ dữ liệu của các con. Không hoàn tác được nên cần xác nhận lại bằng mật khẩu (Google: gõ lại tên đăng nhập)
    và mã xác thực hai bước nếu đang bật; sai tính vào giới hạn 5 lần như đăng nhập, để phiên bị mượn không xóa được gì."""
    key = f"delete:{account.id}"
    if ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
    if account.password_hash is not None:
        confirmed = bool(body.password) and verify_password(body.password, account.password_hash)
        wrong = "Mật khẩu chưa đúng."
    else:
        confirmed = (body.confirm_name or "").strip().lower() == account.username.lower()
        wrong = "Tên đăng nhập gõ lại chưa khớp."
    if not confirmed:
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, wrong)
    _second_factor(db, ctx, account, body.totp_code, key)
    ctx.login_failures.reset(key)
    account_service.delete_account(db, ctx, account)
    sessions.end(request, db, response)  # xóa cookie phiên; các phiên trong cơ sở dữ liệu đã đi theo tài khoản


# ---- xác thực hai bước (TOTP) ----------------------------------------------------------------------


def _totp_attempt(ctx: AppContext, account: Account) -> str:
    """Bật hay tắt cũng bị giới hạn 5 lần sai trong 15 phút: ai đó cầm được phiên cũng không thử dò mã 6 số được."""
    key = f"totp:{account.id}"
    if ctx.login_failures.blocked(key):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Nhập sai quá nhiều lần. Hãy thử lại sau 15 phút.")
    return key


@router.post("/totp/setup", response_model=TotpSetupOut)
def totp_setup(account: Account = Depends(current_account)) -> TotpSetupOut:
    """Bước 1: tạo khóa mới. Chưa bật gì cho tới khi phụ huynh nhập đúng một mã từ ứng dụng xác thực."""
    if account.totp_secret is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Xác thực hai bước đang bật. Muốn đổi điện thoại thì tắt trước rồi bật lại.")
    account.totp_pending = totp.new_secret()
    return TotpSetupOut(secret=account.totp_pending, uri=totp.provisioning_uri(account.totp_pending, account.username))


def _with_codes(account: Account, codes: list[str]) -> TotpEnabledOut:
    return TotpEnabledOut(**_out(account).model_dump(), backup_codes=codes)


@router.post("/totp/enable", response_model=TotpEnabledOut)
def totp_enable(body: TotpCodeIn, account: Account = Depends(current_account), ctx: AppContext = Depends(get_ctx)) -> TotpEnabledOut:
    """Bước 2: mã đúng chứng tỏ điện thoại đã lưu khóa. Từ giờ đăng nhập cần cả mật khẩu và mã.
    Trả kèm bộ mã dự phòng, chỉ hiện lần này."""
    key = _totp_attempt(ctx, account)
    if account.totp_pending is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Hãy bấm “Bật xác thực hai bước” để lấy khóa mới trước.")
    step = totp.match(account.totp_pending, body.code, ctx.clock.now())
    if step is None:
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã chưa đúng. Kiểm tra giờ trên điện thoại, rồi nhập mã đang hiện.")
    account.totp_secret, account.totp_pending, account.totp_last_step = account.totp_pending, None, step
    ctx.login_failures.reset(key)
    return _with_codes(account, backup_codes.replace_all(ctx.settings.secret_key, account, ctx.clock.db_now()))


@router.post("/totp/backup-codes", response_model=TotpEnabledOut)
def totp_new_backup_codes(body: TotpCodeIn, account: Account = Depends(current_account), ctx: AppContext = Depends(get_ctx)) -> TotpEnabledOut:
    """Tạo bộ mã dự phòng mới (bộ cũ hết hiệu lực). Cần một mã 6 số đang hiện: phiên bị mượn không lấy được mã dự phòng."""
    key = _totp_attempt(ctx, account)
    if account.totp_secret is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Xác thực hai bước đang tắt.")
    step = totp.match(account.totp_secret, body.code, ctx.clock.now(), account.totp_last_step)
    if step is None:
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã chưa đúng. Nhập mã 6 số đang hiện trong ứng dụng xác thực.")
    account.totp_last_step = step
    ctx.login_failures.reset(key)
    return _with_codes(account, backup_codes.replace_all(ctx.settings.secret_key, account, ctx.clock.db_now()))


@router.post("/totp/disable", response_model=AccountOut)
def totp_disable(body: TotpCodeIn, account: Account = Depends(current_account), db: Session = Depends(get_db), ctx: AppContext = Depends(get_ctx)) -> AccountOut:
    """Tắt cũng cần một mã đúng (mã 6 số hoặc mã dự phòng): phiên bị mượn trên máy dùng chung không tắt được lớp bảo vệ này."""
    key = _totp_attempt(ctx, account)
    if account.totp_secret is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Xác thực hai bước đang tắt.")
    if not _check_second_factor(db, ctx, account, body.code):
        ctx.login_failures.hit(key)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mã chưa đúng. Nhập mã đang hiện trong ứng dụng xác thực, hoặc một mã dự phòng.")
    account.totp_secret = account.totp_pending = account.totp_last_step = None
    account.backup_codes.clear()
    ctx.login_failures.reset(key)
    return _out(account)


@router.get("/me", response_model=AccountOut)
def me(account: Account = Depends(current_account)) -> AccountOut:
    return _out(account)

