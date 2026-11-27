"""Xác thực hai bước bằng TOTP (đề F5.1, điểm cộng): thuật toán theo RFC 6238, bật, đăng nhập, chống dùng lại, tắt."""

from __future__ import annotations

from datetime import datetime, timezone

from ogk_server import totp

from .helpers import register

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # "12345678901234567890", khóa thử của RFC 6238 (SHA1)


def at(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, tz=timezone.utc)


def test_codes_match_the_rfc_6238_test_vectors() -> None:
    # Bảng phụ lục B của RFC 6238 cho 8 chữ số; 6 chữ số là 6 chữ số cuối.
    for seconds, eight in ((59, "94287082"), (1111111109, "07081804"), (1234567890, "89005924"), (2000000000, "69279037")):
        assert totp.code_at(RFC_SECRET, seconds // 30) == eight[-6:]


def test_one_step_of_clock_drift_is_fine_but_old_or_reused_codes_are_not() -> None:
    now = at(1234567890)
    step = totp.step_of(now)
    assert totp.match(RFC_SECRET, totp.code_at(RFC_SECRET, step - 1), now) == step - 1
    assert totp.match(RFC_SECRET, "005 924", now) == step  # dấu cách người dùng gõ thêm không sao
    assert totp.match(RFC_SECRET, totp.code_at(RFC_SECRET, step - 2), now) is None
    assert totp.match(RFC_SECRET, "005924", now, last_step=step) is None  # mã vừa dùng không dùng lại được
    assert totp.match(RFC_SECRET, "12345", now) is None


def test_a_new_secret_is_160_bits_and_the_uri_is_what_authenticator_apps_read() -> None:
    secret = totp.new_secret()
    assert len(secret) == 32 and secret.isalnum()
    uri = totp.provisioning_uri(secret, "an.me")
    assert uri.startswith("otpauth://totp/Gi%E1%BB%9D%20Xanh%3Aan.me?secret=" + secret)
    assert "digits=6" in uri and "period=30" in uri


def _enable(client, parent, clock) -> str:  # noqa: ANN001
    setup = client.post("/auth/totp/setup", headers=parent)
    assert setup.status_code == 200, setup.text
    secret = setup.json()["secret"]
    assert client.get("/auth/me", headers=parent).json()["totpEnabled"] is False  # chưa nhập mã thì chưa bật
    enabled = client.post("/auth/totp/enable", headers=parent, json={"code": totp.code_at(secret, totp.step_of(clock.now))})
    assert enabled.status_code == 200 and enabled.json()["totpEnabled"] is True
    return secret


def test_after_enabling_a_login_needs_the_password_and_a_fresh_code(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    secret = _enable(client, parent, clock)

    login = {"id": "an.me", "password": "matkhau123"}
    asked = client.post("/auth/login", json=login)
    assert asked.status_code == 401 and asked.json()["detail"]["code"] == "totp_required"
    clock.advance(seconds=30)  # mã lúc bật đã dùng: chờ sang mã mới
    code = totp.code_at(secret, totp.step_of(clock.now))
    assert client.post("/auth/login", json=login | {"totpCode": code}).status_code == 200
    again = client.post("/auth/login", json=login | {"totpCode": code})
    assert again.status_code == 401 and again.json()["detail"]["code"] == "totp_wrong"  # mã bị nhìn trộm không dùng lại được


def test_wrong_codes_count_toward_the_five_failed_logins_lock(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    _enable(client, parent, clock)
    login = {"id": "an.me", "password": "matkhau123", "totpCode": "000000"}
    for _ in range(5):
        client.post("/auth/login", json=login)
    assert client.post("/auth/login", json=login).status_code == 429


def test_a_wrong_code_does_not_enable_and_turning_it_off_needs_a_code_too(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    client.post("/auth/totp/setup", headers=parent)
    assert client.post("/auth/totp/enable", headers=parent, json={"code": "000000"}).status_code == 400
    assert client.get("/auth/me", headers=parent).json()["totpEnabled"] is False

    secret = _enable(client, parent, clock)
    assert client.post("/auth/totp/disable", headers=parent, json={"code": "000000"}).status_code == 400
    clock.advance(seconds=30)
    off = client.post("/auth/totp/disable", headers=parent, json={"code": totp.code_at(secret, totp.step_of(clock.now))})
    assert off.status_code == 200 and off.json()["totpEnabled"] is False
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 200


def test_the_secret_is_stored_encrypted(client, clock, app) -> None:
    parent = register(client)
    client.cookies.clear()
    secret = _enable(client, parent, clock)
    with app.state.ctx.session_factory() as db:
        raw = db.connection().exec_driver_sql("SELECT totp_secret FROM accounts").scalar()
    assert raw.startswith("enc1:") and secret not in raw


# ---- mã dự phòng ---------------------------------------------------------------------------------------


def _enable_with_codes(client, parent, clock) -> tuple[str, list[str]]:  # noqa: ANN001
    secret = client.post("/auth/totp/setup", headers=parent).json()["secret"]
    enabled = client.post("/auth/totp/enable", headers=parent, json={"code": totp.code_at(secret, totp.step_of(clock.now))})
    assert enabled.status_code == 200, enabled.text
    body = enabled.json()
    assert body["backupCodesLeft"] == len(body["backupCodes"]) == 10
    return secret, body["backupCodes"]


def test_enabling_gives_ten_readable_one_time_codes_that_the_server_only_keeps_hashed(client, clock, app) -> None:
    parent = register(client)
    _, codes = _enable_with_codes(client, parent, clock)
    assert len(set(codes)) == 10
    assert all(len(c) == 11 and c[5] == "-" and not set(c) & set("O0I1L") for c in codes)
    assert client.get("/auth/me", headers=parent).json()["backupCodesLeft"] == 10
    from sqlalchemy import select

    from ogk_server.models import BackupCode

    with app.state.ctx.session_factory() as db:
        stored = {row.code_hash for row in db.scalars(select(BackupCode))}
    assert len(stored) == 10 and not stored & {c.replace("-", "") for c in codes}


def test_a_backup_code_signs_in_once_when_the_phone_is_lost(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    _, codes = _enable_with_codes(client, parent, clock)
    login = {"id": "an.me", "password": "matkhau123"}
    # Gõ thường, không gạch nối, thêm dấu cách vẫn được.
    typed = codes[0].replace("-", "").lower()
    assert client.post("/auth/login", json=login | {"totpCode": f" {typed} "}).status_code == 200
    again = client.post("/auth/login", json=login | {"totpCode": codes[0]})
    assert again.status_code == 401 and again.json()["detail"]["code"] == "totp_wrong"
    assert client.post("/auth/login", json=login | {"totpCode": codes[1]}).status_code == 200
    me = client.get("/auth/me", headers=parent).json()
    assert me["backupCodesLeft"] == 8


def test_wrong_backup_codes_count_toward_the_lock(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    _enable_with_codes(client, parent, clock)
    login = {"id": "an.me", "password": "matkhau123", "totpCode": "AAAAA-AAAAA"}
    for _ in range(5):
        assert client.post("/auth/login", json=login).status_code == 401
    assert client.post("/auth/login", json=login).status_code == 429


def test_a_backup_code_can_turn_two_step_off_and_that_clears_the_rest(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    _, codes = _enable_with_codes(client, parent, clock)
    off = client.post("/auth/totp/disable", headers=parent, json={"code": codes[0]})
    assert off.status_code == 200 and off.json()["totpEnabled"] is False and off.json()["backupCodesLeft"] == 0


def test_new_backup_codes_need_a_fresh_six_digit_code_and_retire_the_old_ones(client, clock) -> None:
    parent = register(client)
    client.cookies.clear()
    secret, old = _enable_with_codes(client, parent, clock)
    assert client.post("/auth/totp/backup-codes", headers=parent, json={"code": old[0]}).status_code == 400  # mã dự phòng không đủ để xin bộ mới
    clock.advance(seconds=30)
    fresh = client.post("/auth/totp/backup-codes", headers=parent, json={"code": totp.code_at(secret, totp.step_of(clock.now))})
    assert fresh.status_code == 200, fresh.text
    new = fresh.json()["backupCodes"]
    assert len(new) == 10 and not set(new) & set(old)
    login = {"id": "an.me", "password": "matkhau123"}
    assert client.post("/auth/login", json=login | {"totpCode": old[1]}).status_code == 401
    assert client.post("/auth/login", json=login | {"totpCode": new[0]}).status_code == 200


def test_new_backup_codes_are_refused_while_two_step_is_off(client) -> None:
    parent = register(client)
    assert client.post("/auth/totp/backup-codes", headers=parent, json={"code": "123456"}).status_code == 409
