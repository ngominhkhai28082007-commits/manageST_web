from __future__ import annotations

from sqlalchemy import select, text

from ogk_server.db import init_db, make_engine
from ogk_server.models import AuditEntry

from .helpers import enroll, register


def _entries(app):
    with app.state.ctx.session_factory() as db:
        return list(db.scalars(select(AuditEntry).order_by(AuditEntry.id)))


def test_a_parent_action_records_the_ip_and_only_the_parent_sees_it(client, app):
    fam = enroll(client, register(client))
    assert fam.get(f"/reports/{fam.child_id}").status_code == 200  # phụ huynh xem báo cáo: một dòng nhật ký
    parent_rows = [e for e in _entries(app) if e.actor == "parent" and e.action == "Xem báo cáo"]
    assert parent_rows and all(e.ip == "testclient" for e in parent_rows)  # TestClient gọi từ máy tên "testclient"

    seen_by_parent = fam.get("/audit", params={"childId": fam.child_id, "pageSize": 100}).json()["items"]
    assert any(item["ip"] == "testclient" for item in seen_by_parent)

    # Quy định 4: trẻ xem nhật ký những lần phụ huynh xem mình, nhưng không nhận IP của phụ huynh.
    for response in (fam.dget("/audit/views"), fam.dget("/transparency")):
        assert response.status_code == 200
        assert "testclient" not in response.text and '"ip"' not in response.text


def test_the_childs_own_actions_never_store_an_ip(client, app):
    fam = enroll(client, register(client))
    assert fam.dpost("/requests", {"kind": "time", "minutes": 15, "reason": "Làm bài"}).status_code == 201
    rows = [e for e in _entries(app) if e.actor in ("child", "system")]
    assert rows and all(e.ip is None for e in rows)


def test_an_old_database_without_the_ip_column_gets_it_added_and_keeps_its_rows(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'cu.db'}")
    with engine.begin() as conn:  # bảng audit đúng như bản phát hành trước: chưa có cột ip
        conn.execute(
            text(
                "CREATE TABLE audit (id INTEGER PRIMARY KEY AUTOINCREMENT, at DATETIME NOT NULL, actor VARCHAR(8) NOT NULL, "
                "child_id VARCHAR(32), action VARCHAR(100) NOT NULL, detail TEXT NOT NULL)"
            )
        )
        conn.execute(text("INSERT INTO audit (at, actor, child_id, action, detail) VALUES ('2026-10-01 00:00:00', 'parent', NULL, 'Xem báo cáo', '—')"))
    init_db(engine)
    init_db(engine)  # chạy lần hai không lỗi (cột đã có)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT action, ip FROM audit")).all() == [("Xem báo cáo", None)]


def test_an_old_devices_table_gets_the_parent_locked_column_unlocked(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'cu.db'}")
    with engine.begin() as conn:  # bảng devices như bản trước: chưa có cột parent_locked
        conn.execute(text("CREATE TABLE devices (id VARCHAR(32) PRIMARY KEY, name VARCHAR(100) NOT NULL)"))
        conn.execute(text("INSERT INTO devices (id, name) VALUES ('dev_1', 'Máy cũ')"))
    init_db(engine)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT name, parent_locked FROM devices")).all() == [("Máy cũ", 0)]


def test_the_web_sync_snapshot_carries_the_ip_for_the_parent_only(client, app):
    fam = enroll(client, register(client))
    assert fam.get(f"/reports/{fam.child_id}").status_code == 200

    parent_rows = fam.get("/sync/parent").json()["audit"]
    assert any(row["actor"] == "parent" and row["ip"] == "testclient" for row in parent_rows)
    assert all("ip" not in row for row in parent_rows if row["actor"] != "parent")  # chỉ việc của phụ huynh mới có IP

    # Gói cho máy trẻ dùng chung hàm dựng, nên phải chắc chắn không lọt IP nào.
    child_view = fam.dget("/sync/device")
    assert child_view.status_code == 200
    assert "testclient" not in child_view.text and '"ip"' not in child_view.text
