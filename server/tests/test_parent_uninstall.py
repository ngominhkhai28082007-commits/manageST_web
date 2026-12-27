"""Phụ huynh gỡ app ngay trên máy trẻ bằng mật khẩu của mình (đề F4.5). Trẻ tự gỡ vẫn không cần mật khẩu nào."""

from __future__ import annotations

from sqlalchemy import select

from ogk_server import totp
from ogk_server.models import AuditEntry

from .helpers import add_device, enroll, register

PATH = "/devices/self/uninstall-by-parent"
ACTION = "Gỡ app bằng mật khẩu phụ huynh"


def _status(fam) -> str:  # noqa: ANN001
    return fam.get("/sync/parent").json()["devices"][0]["status"]


def test_the_parents_password_uninstalls_and_the_event_is_logged_as_the_parents(client):
    fam = enroll(client, register(client))
    assert fam.dpost(PATH, {"password": "matkhau123"}).status_code == 204
    assert _status(fam) == "uninstalled"
    assert fam.dpost("/events/heartbeat", {}).status_code == 403  # ngừng quản lý ngay
    row = next(e for e in fam.get("/sync/parent").json()["audit"] if e["action"] == ACTION)
    assert row["actor"] == "parent" and row["detail"] == "Máy tính của An"
    # Trẻ cũng thấy đúng dòng đó (Quy định 4).
    assert ACTION in [e["action"] for e in fam.dget("/sync/device").json()["audit"]]


def test_the_log_line_does_not_store_the_childs_ip(client, app):
    fam = enroll(client, register(client))
    fam.dpost(PATH, {"password": "matkhau123"})
    with app.state.ctx.session_factory() as db:
        assert db.scalars(select(AuditEntry).where(AuditEntry.action == ACTION)).one().ip is None


def test_a_wrong_password_changes_nothing_and_is_not_mistaken_for_a_dead_token(client):
    fam = enroll(client, register(client))
    r = fam.dpost(PATH, {"password": "sai-mat-khau"})
    assert r.status_code == 400  # 401 hay 403 thì agent hiểu nhầm là token hỏng hoặc đã thu hồi
    assert r.json()["detail"] == "Mật khẩu chưa đúng."
    assert _status(fam) == "online"
    assert ACTION not in [e["action"] for e in fam.get("/sync/parent").json()["audit"]]


def test_five_wrong_tries_lock_it_on_every_machine_but_not_the_childs_own_uninstall(client):
    fam = enroll(client, register(client))
    second = add_device(fam)
    for _ in range(5):
        assert fam.dpost(PATH, {"password": "sai-mat-khau"}).status_code == 400
    assert fam.dpost(PATH, {"password": "matkhau123"}).status_code == 429
    assert client.post(PATH, headers=second, json={"password": "matkhau123"}).status_code == 429
    # Dò sai trên máy trẻ không được khóa phụ huynh ra khỏi trang của mình, và trẻ vẫn tự gỡ được.
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 200
    assert fam.dpost("/devices/self/uninstall").status_code == 204


def test_another_familys_password_does_not_work(client):
    fam = enroll(client, register(client))
    register(client, "binh.bo", "0987654321", "matkhaukhac1")
    assert fam.dpost(PATH, {"password": "matkhaukhac1"}).status_code == 400
    assert _status(fam) == "online"


def test_with_two_step_on_the_code_is_needed_too(client, clock):
    fam = enroll(client, register(client))
    secret = fam.post("/auth/totp/setup").json()["secret"]
    codes = fam.post("/auth/totp/enable", {"code": totp.code_at(secret, totp.step_of(clock.now))}).json()["backupCodes"]

    missing = fam.dpost(PATH, {"password": "matkhau123"})
    assert missing.status_code == 400 and missing.json()["detail"]["code"] == "totp_required"
    wrong = fam.dpost(PATH, {"password": "matkhau123", "totpCode": "000000"})
    assert wrong.status_code == 400 and wrong.json()["detail"]["code"] == "totp_wrong"
    assert _status(fam) == "online"
    assert fam.dpost(PATH, {"password": "matkhau123", "totpCode": codes[0]}).status_code == 204
    assert _status(fam) == "uninstalled"


def test_a_google_account_has_no_password_and_is_told_what_to_do_instead(client):
    token = client.post("/auth/google", json={"email": "me.an@gmail.com", "create": True}).json()["token"]
    fam = enroll(client, {"Authorization": f"Bearer {token}"})
    r = fam.dpost(PATH, {"password": "me.an@gmail.com"})
    assert r.status_code == 409 and "Google" in r.json()["detail"]
    assert _status(fam) == "online"


def test_a_parent_session_cannot_call_it_and_a_stopped_machine_is_refused(client):
    fam = enroll(client, register(client))
    assert fam.post(PATH, {"password": "matkhau123"}).status_code == 401
    fam.dpost("/devices/self/uninstall")
    assert fam.dpost(PATH, {"password": "matkhau123"}).status_code == 403
