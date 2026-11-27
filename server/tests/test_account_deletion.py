"""Xóa tài khoản và hạn lưu cho yêu cầu, lệnh, nhật ký (Quy định 4: chủ dữ liệu có quyền xóa; không lưu quá hạn đã công bố)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select

from ogk_server import totp
from ogk_server.models import Account, AuditEntry, Child, Command, Deletion, Device, Request, UsageEvent
from ogk_server.retention import purge_expired

from .helpers import bearer, enroll, full_policy, register

TIME = {"kind": "time", "minutes": 15, "reason": "Làm bài tập"}


def count(app, model) -> int:  # noqa: ANN001
    with app.state.ctx.session_factory() as db:
        return db.scalar(select(func.count()).select_from(model))


def family(client):  # noqa: ANN001, ANN201
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    return fam


def test_deleting_the_account_removes_every_trace_and_the_device_is_told_to_stop(client, app) -> None:  # noqa: ANN001
    fam = family(client)
    fam.dpost("/requests", TIME)
    fam.client.delete(f"/children/{fam.child_id}/data", headers=fam.parent)  # tạo cả bản ghi "xóa dữ liệu"
    fam.dpost("/requests", TIME)
    assert count(app, Request) == 1 and count(app, AuditEntry) > 0 and count(app, Deletion) == 1

    r = client.post("/auth/account/delete", headers=fam.parent, json={"password": "matkhau123"})
    assert r.status_code == 204, r.text
    for model in (Account, Child, Device, Request, Command, UsageEvent, AuditEntry, Deletion):
        assert count(app, model) == 0, model
    assert client.get("/auth/me", headers=fam.parent).status_code == 401  # phiên đi theo tài khoản
    assert client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).status_code == 401
    assert fam.dpost("/events", {"events": []}).status_code == 401  # token máy không còn thuộc ai


def test_only_the_account_asking_is_deleted(client, app) -> None:  # noqa: ANN001
    mine = family(client)
    other = enroll(client, register(client, username="co.lan", phone="0912345679"), child_name="Bé Na")
    assert client.post("/auth/account/delete", headers=mine.parent, json={"password": "matkhau123"}).status_code == 204
    assert count(app, Account) == 1 and count(app, Child) == 1
    assert other.get("/children").json()[0]["name"] == "Bé Na"
    with app.state.ctx.session_factory() as db:
        assert db.scalar(select(func.count()).select_from(AuditEntry).where(AuditEntry.child_id == other.child_id)) > 0


def test_a_wrong_password_deletes_nothing_and_five_misses_lock_it(client, app) -> None:  # noqa: ANN001
    fam = family(client)
    for _ in range(5):
        r = client.post("/auth/account/delete", headers=fam.parent, json={"password": "sai-mat-khau"})
        assert r.status_code == 400
    assert client.post("/auth/account/delete", headers=fam.parent, json={"password": "matkhau123"}).status_code == 429
    assert count(app, Account) == 1
    assert client.post("/auth/account/delete", headers=fam.parent, json={}).status_code in (400, 429)


def test_two_step_login_is_also_needed_to_delete(client, app, clock) -> None:  # noqa: ANN001
    parent = register(client)
    secret = client.post("/auth/totp/setup", headers=parent).json()["secret"]
    client.post("/auth/totp/enable", headers=parent, json={"code": totp.code_at(secret, totp.step_of(clock.now))})
    asked = client.post("/auth/account/delete", headers=parent, json={"password": "matkhau123"})
    assert asked.status_code == 401 and asked.json()["detail"]["code"] == "totp_required"
    assert count(app, Account) == 1
    clock.advance(seconds=30)
    done = client.post(
        "/auth/account/delete", headers=parent, json={"password": "matkhau123", "totpCode": totp.code_at(secret, totp.step_of(clock.now))}
    )
    assert done.status_code == 204 and count(app, Account) == 0


def test_a_google_account_confirms_by_typing_its_name_back(client, app) -> None:  # noqa: ANN001
    token = client.post("/auth/google", json={"email": "an@example.com", "create": True}).json()["token"]
    headers = bearer(token)
    assert client.post("/auth/account/delete", headers=headers, json={"confirmName": "ai-do-khac"}).status_code == 400
    assert client.post("/auth/account/delete", headers=headers, json={"confirmName": " An@Example.com "}).status_code == 204
    assert count(app, Account) == 0


def test_retention_also_purges_old_requests_commands_and_audit_but_keeps_fresh_ones(client, app, clock) -> None:  # noqa: ANN001
    fam = family(client)
    fam.client.delete(f"/children/{fam.child_id}/data", headers=fam.parent)  # tạo cả lệnh "xóa dữ liệu" và bản ghi xóa
    fam.dpost("/requests", TIME)
    old = (count(app, Request), count(app, Command), count(app, AuditEntry), count(app, Deletion))
    assert all(n > 0 for n in old)

    clock.advance(days=91)
    fresh = bearer(client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).json()["token"])  # phiên cũ đã hết hạn
    assert client.post(f"/devices/{fam.device_id}/pause", headers=fresh).status_code == 201  # một lệnh và một dòng nhật ký mới
    ctx = app.state.ctx
    with ctx.session_factory() as db:
        removed = purge_expired(db, ctx)
        db.commit()
    assert removed >= sum(old)
    assert count(app, Request) == 0 and count(app, Deletion) == 0
    assert count(app, Command) == 1  # chỉ còn lệnh vừa tạo
    with ctx.session_factory() as db:
        oldest = db.scalar(select(func.min(AuditEntry.at)))
    assert oldest is not None and oldest >= ctx.clock.db_now() - timedelta(days=1)  # chỉ còn nhật ký của việc vừa làm

    clock.advance(days=10)
    with ctx.session_factory() as db:
        assert purge_expired(db, ctx) == 0
