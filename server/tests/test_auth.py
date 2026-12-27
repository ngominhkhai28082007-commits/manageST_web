from __future__ import annotations

from fastapi.testclient import TestClient

from ogk_server.clock import Clock
from ogk_server.db import make_engine
from ogk_server.main import create_app

from .conftest import make_settings
from .helpers import bearer, register


def test_register_then_me(client):
    parent = register(client)
    me = client.get("/auth/me", headers=parent)
    assert me.status_code == 200
    assert me.json()["username"] == "an.me"
    assert me.json()["phone"] == "0912345678"


def test_register_validation_messages_match_the_web_app(client):
    bad_phone = client.post("/auth/register", json={"phone": "09123", "username": "an.me", "password": "matkhau123"})
    assert bad_phone.status_code == 422
    assert "Số điện thoại không hợp lệ." in bad_phone.text

    digits_only = client.post("/auth/register", json={"phone": "0987654321", "username": "12345", "password": "matkhau123"})
    assert "ít nhất một chữ cái" in digits_only.text

    short = client.post("/auth/register", json={"phone": "0987654321", "username": "be.na", "password": "123"})
    assert short.status_code == 422
    nine = client.post("/auth/register", json={"phone": "0987654321", "username": "be.na", "password": "matkhau12"})
    assert nine.status_code == 422  # đề: tối thiểu 10 ký tự, 9 chưa đủ
    ten = client.post("/auth/register", json={"phone": "0987654321", "username": "be.na", "password": "matkhau123"})
    assert ten.status_code == 201


def test_register_duplicates_are_rejected_even_with_phone_spacing(client):
    register(client)
    same_name = client.post("/auth/register", json={"phone": "0987654321", "username": "AN.ME", "password": "matkhau123"})
    assert same_name.status_code == 409
    assert same_name.json()["detail"] == "Tên đăng nhập đã được dùng."
    same_phone = client.post("/auth/register", json={"phone": "0912 345 678", "username": "be.na", "password": "matkhau123"})
    assert same_phone.status_code == 409
    assert same_phone.json()["detail"] == "Số điện thoại đã được dùng."


def test_login_by_username_or_phone_and_one_generic_failure_message(client):
    register(client)
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 200
    assert client.post("/auth/login", json={"id": "0912 345 678", "password": "matkhau123"}).status_code == 200
    wrong = client.post("/auth/login", json={"id": "an.me", "password": "sai-mat-khau"})
    unknown = client.post("/auth/login", json={"id": "khong.co", "password": "matkhau123"})
    # Cùng một câu cho "sai mật khẩu" và "không có tài khoản": không lộ ai có tài khoản.
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_repeated_failed_logins_are_throttled(client):
    register(client)
    for _ in range(5):
        assert client.post("/auth/login", json={"id": "an.me", "password": "sai"}).status_code == 401
    blocked = client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"})
    assert blocked.status_code == 429  # đủ 5 lần sai thì ngay cả mật khẩu đúng cũng bị khóa tạm


def test_four_wrong_passwords_do_not_lock_and_a_right_one_clears_the_count(client):
    register(client)
    for _ in range(4):
        assert client.post("/auth/login", json={"id": "an.me", "password": "sai"}).status_code == 401
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 200
    # Đăng nhập đúng đã xóa số lần sai: lại phải sai đủ 5 lần mới bị khóa.
    for _ in range(5):
        assert client.post("/auth/login", json={"id": "an.me", "password": "sai"}).status_code == 401
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 429


def test_the_reset_password_must_also_have_at_least_ten_characters(client):
    register(client)
    code = client.post("/auth/password/forgot", json={"id": "an.me"}).json()["devCode"]
    token = client.post("/auth/password/verify", json={"id": "an.me", "code": code}).json()["resetToken"]
    nine = client.post("/auth/password/reset", json={"resetToken": token, "password": "matkhau12"})
    assert nine.status_code == 422
    assert client.post("/auth/password/reset", json={"resetToken": token, "password": "matkhau123"}).status_code == 204


def test_protected_routes_need_a_valid_unexpired_token(client, clock):
    assert client.get("/children").status_code == 401
    assert client.get("/children", headers=bearer("khong-phai-token")).status_code == 401
    parent = register(client)
    assert client.get("/children", headers=parent).status_code == 200
    clock.advance(hours=13)  # token sống 12 giờ
    expired = client.get("/children", headers=parent)
    assert expired.status_code == 401
    assert "hết hạn" in expired.json()["detail"]


def test_google_new_account_needs_confirmation_then_signs_in_directly(client):
    email = "tenminhhoa@gmail.com"
    assert client.post("/auth/google", json={"email": email}).status_code == 404
    created = client.post("/auth/google", json={"email": email, "create": True})
    assert created.status_code == 200 and created.json()["created"] is True
    again = client.post("/auth/google", json={"email": email.upper()})
    assert again.status_code == 200 and again.json()["created"] is False
    assert client.post("/auth/google", json={"email": "khong-phai-email"}).status_code == 422


def test_google_accounts_have_no_password_and_cannot_log_in_with_one(client):
    client.post("/auth/google", json={"email": "a@gmail.com", "create": True})
    assert client.post("/auth/login", json={"id": "a@gmail.com", "password": "bat-ky-gi-8-ky-tu"}).status_code == 401


def test_outside_dev_mode_knowing_a_google_email_is_not_enough_to_sign_in(clock):
    """Máy chủ chưa kiểm id_token do Google ký, nên khi chạy thật phải từ chối: nếu không, ai biết email cũng vào được tài khoản."""
    engine = make_engine("sqlite:///:memory:")
    body = {"email": "me@example.com", "create": True}
    with TestClient(create_app(make_settings(), Clock("Asia/Ho_Chi_Minh", now_fn=lambda: clock.now), engine)) as dev:
        assert dev.post("/auth/google", json=body).status_code == 200  # tài khoản có sẵn từ lúc chạy thử
    with TestClient(create_app(make_settings(dev_mode=False), Clock("Asia/Ho_Chi_Minh", now_fn=lambda: clock.now), engine)) as real:
        for attempt in (body, {"email": "me@example.com"}, {"email": "nguoi-moi@example.com", "create": True}):
            refused = real.post("/auth/google", json=attempt)
            assert refused.status_code == 403
            assert "Google" in refused.json()["detail"]
            assert not refused.cookies


def test_forgot_password_flow_and_old_sessions_are_logged_out(client):
    old = register(client)
    r = client.post("/auth/password/forgot", json={"id": "an.me"})
    assert r.status_code == 202
    code = r.json()["devCode"]  # chế độ phát triển trả mã về luôn

    wrong = client.post("/auth/password/verify", json={"id": "an.me", "code": "000000" if code != "000000" else "111111"})
    assert wrong.status_code == 400
    ok = client.post("/auth/password/verify", json={"id": "an.me", "code": code})
    assert ok.status_code == 200
    reset = client.post("/auth/password/reset", json={"resetToken": ok.json()["resetToken"], "password": "matkhaumoi1"})
    assert reset.status_code == 204

    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 401
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhaumoi1"}).status_code == 200
    # Phiên cũ bị đăng xuất, và reset token không dùng lại được.
    assert client.get("/auth/me", headers=old).status_code == 401
    again = client.post("/auth/password/reset", json={"resetToken": ok.json()["resetToken"], "password": "matkhaukhac1"})
    assert again.status_code == 400


def test_forgot_password_does_not_reveal_whether_the_account_exists(client):
    register(client)
    known = client.post("/auth/password/forgot", json={"id": "an.me"})
    unknown = client.post("/auth/password/forgot", json={"id": "khong.co"})
    assert known.status_code == unknown.status_code == 202
    assert known.json()["message"] == unknown.json()["message"]
    assert "devCode" not in unknown.json()


def test_otp_is_locked_after_too_many_wrong_guesses_and_expires(client, clock, app):
    register(client)
    code = client.post("/auth/password/forgot", json={"id": "an.me"}).json()["devCode"]
    wrong = "123456" if code != "123456" else "654321"
    for _ in range(5):
        assert client.post("/auth/password/verify", json={"id": "an.me", "code": wrong}).status_code == 400
    # Đã đoán sai 5 lần: ngay cả mã ĐÚNG cũng bị từ chối.
    assert client.post("/auth/password/verify", json={"id": "an.me", "code": code}).status_code == 429

    app.state.ctx.login_failures._hits.clear()  # coi như đã qua 15 phút khóa
    code2 = client.post("/auth/password/forgot", json={"id": "an.me"}).json()["devCode"]
    clock.advance(minutes=6)  # mã sống 5 phút
    assert client.post("/auth/password/verify", json={"id": "an.me", "code": code2}).status_code == 400


def test_production_mode_never_returns_the_otp(app):
    settings = make_settings(dev_mode=False)
    with TestClient(create_app(settings, engine=make_engine(settings.database_url))) as c:
        register(c)
        assert "devCode" not in c.post("/auth/password/forgot", json={"id": "an.me"}).json()


def test_asking_for_new_codes_does_not_give_more_guesses(client, app):
    """Mỗi mã chỉ cho 5 lần sai, nhưng xin mã mới thì không được thêm lượt: 5 lần sai cộng dồn theo tài khoản trong 15 phút.
    Không thì cứ xin mã mới là đoán được mãi (900.000 khả năng)."""
    register(client)
    for _ in range(5):
        code = client.post("/auth/password/forgot", json={"id": "an.me"}).json()["devCode"]
        wrong = "123456" if code != "123456" else "654321"
        assert client.post("/auth/password/verify", json={"id": "an.me", "code": wrong}).status_code == 400
    code = client.post("/auth/password/forgot", json={"id": "an.me"}).json()["devCode"]
    blocked = client.post("/auth/password/verify", json={"id": "an.me", "code": code})
    assert blocked.status_code == 429 and "15 phút" in blocked.json()["detail"]

    app.state.ctx.login_failures._hits.clear()  # hết 15 phút
    assert client.post("/auth/password/verify", json={"id": "an.me", "code": code}).status_code == 200
