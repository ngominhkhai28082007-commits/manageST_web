"""Vai trò admin tối thiểu (E5, đề F5.6): xem danh sách tài khoản, không xem dữ liệu của trẻ."""

from __future__ import annotations

import json

from ogk_server.routers import admin

from .helpers import enroll, register


def make_admin(client, username: str) -> None:  # noqa: ANN001
    from ogk_server.models import Account

    factory = client.app.state.ctx.session_factory
    with factory() as db:
        db.query(Account).filter(Account.username == username).update({"role": "admin"})
        db.commit()


def test_an_admin_sees_accounts_and_counts_but_no_child_data(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client), child_name="Bé An")
    boss = register(client, username="quan.tri", phone="0912345679")
    make_admin(client, "quan.tri")
    rows = client.get("/admin/accounts", headers=boss).json()
    family_row = next(r for r in rows if r["username"] == "an.me")
    assert family_row == {**family_row, "role": "parent", "children": 1, "devices": 1}
    assert set(family_row) == {"id", "username", "role", "createdAt", "children", "devices"}
    assert "Bé An" not in json.dumps(rows) and "0912345678" not in json.dumps(rows)  # không tên trẻ, không số điện thoại
    # Admin không mở được trẻ của gia đình khác: kiểm quyền sở hữu vẫn áp dụng.
    assert client.get(f"/reports/{fam.child_id}", headers=boss).status_code == 404
    assert client.get(f"/policy/{fam.child_id}", headers=boss).status_code == 404


def test_a_parent_or_a_device_cannot_use_the_admin_list(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    assert client.get("/admin/accounts", headers=fam.parent).status_code == 403
    assert client.get("/admin/accounts", headers=fam.device).status_code == 401
    client.cookies.clear()  # bỏ cookie phiên còn lại từ lúc đăng ký
    assert client.get("/admin/accounts").status_code == 401


def test_admin_is_granted_only_from_the_server_command_line(tmp_path, monkeypatch, capsys) -> None:  # noqa: ANN001
    monkeypatch.setenv("OGK_DATABASE_URL", f"sqlite:///{tmp_path / 'ogk.db'}")
    assert admin.main(["khong.co"]) == 1
    from ogk_server.config import Settings
    from ogk_server.db import init_db, make_engine, make_session_factory
    from ogk_server.models import Account

    engine = make_engine(Settings().database_url)
    init_db(engine)
    with make_session_factory(engine)() as db:
        db.add(Account(username="an.me", display_name="an.me", phone="0912345678", created_at=__import__("datetime").datetime(2026, 10, 22)))
        db.commit()
    assert admin.main(["an.me"]) == 0 and "vai trò admin" in capsys.readouterr().out
    assert admin.main(["an.me", "--bo"]) == 0 and "vai trò parent" in capsys.readouterr().out
