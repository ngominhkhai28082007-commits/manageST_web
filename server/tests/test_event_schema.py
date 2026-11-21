"""Lược đồ sự kiện theo đề F3.1: ts, device_id, child_id, type, subject, duration_sec, policy_id; type thuộc 9 giá trị;
subject là mã ứng dụng hoặc tên miền cấp hai."""

from __future__ import annotations

from sqlalchemy import inspect, select, text

from ogk_server.db import init_db, make_engine
from ogk_server.event_types import EVENT_TYPES, second_level
from ogk_server.models import UsageEvent

from .conftest import START
from .helpers import enroll, full_policy, register


def iso(minutes: int = 0) -> str:
    from datetime import timedelta

    return (START + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_event(event_id: str, type_: str, subject: str, duration_sec: int = 0, policy_id: int | None = 2) -> dict:
    return {"clientEventId": event_id, "ts": iso(-1), "type": type_, "subject": subject, "durationSec": duration_sec, "policyId": policy_id}


def family(client):
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    return fam


def _rows(app) -> list[UsageEvent]:
    with app.state.ctx.session_factory() as db:
        return list(db.scalars(select(UsageEvent).order_by(UsageEvent.id)))


def test_the_table_holds_exactly_the_fields_of_the_assignment(client, app):  # client: ứng dụng đã khởi động, bảng đã có
    with app.state.ctx.session_factory() as db:
        columns = {c["name"] for c in inspect(db.connection()).get_columns("usage_events")}
    # Hai cột kỹ thuật ngoài đề, có mục đích ghi trong PRIVACY.md: chống đếm trùng và gom theo ngày.
    assert columns == {"id", "ts", "device_id", "child_id", "type", "subject", "duration_sec", "policy_id", "client_event_id", "local_date"}
    assert len(EVENT_TYPES) == 9


def test_second_level_domains():
    assert second_level("www.hoctructuyen.example") == "hoctructuyen.example"
    assert second_level("lop5.hoc.edu.vn") == "hoc.edu.vn"
    assert second_level("news.bbc.co.uk") == "bbc.co.uk"
    assert second_level("example.com") == "example.com"


def test_new_format_events_are_stored_as_sent_and_domains_cut_to_the_second_level(client, app):
    fam = family(client)
    batch = {
        "events": [
            new_event("a1", "app_start", "app-learn"),
            new_event("a2", "app_stop", "app-learn", 600),
            new_event("d1", "domain_query", "WWW.Lop5.Hoc.Edu.Vn", 120),
            new_event("b1", "blocked_domain", "m.video.example"),
            new_event("q1", "quota_warning", "quota"),
        ]
    }
    assert fam.dpost("/events", batch).json()["accepted"] == 5
    rows = {r.client_event_id: r for r in _rows(app)}
    assert (rows["a2"].type, rows["a2"].subject, rows["a2"].duration_sec, rows["a2"].policy_id) == ("app_stop", "app-learn", 600, 2)
    assert rows["d1"].subject == "hoc.edu.vn" and rows["b1"].subject == "video.example"
    report = fam.get(f"/reports/{fam.child_id}").json()
    assert report["used"] == 10  # chỉ app_stop cộng vào giờ dùng; app_start và quota_warning thì không
    assert report["blockedToday"] == 1
    assert report["topDomains"][0]["domain"] == "hoc.edu.vn"


def test_types_and_durations_are_checked(client):
    fam = family(client)
    bad = [
        new_event("x1", "unlock_request", "quota"),  # loại này chỉ máy chủ ghi
        new_event("x2", "spy", "a"),
        new_event("x3", "app_stop", "app-learn", 0),  # quãng dùng phải có thời lượng
        new_event("x4", "locked", "a", 30),  # bị chặn không mang thời lượng
        new_event("x5", "app_stop", "app-learn", 60) | {"url": "https://x.example/a"},  # trường lạ: từ chối (dữ liệu tối thiểu)
    ]
    for event in bad:
        assert fam.dpost("/events", {"events": [event]}).status_code == 422, event["clientEventId"]


def test_the_server_logs_requests_and_granted_overrides_as_events(client, app):
    fam = family(client)
    request = fam.dpost("/requests", {"kind": "time", "minutes": 30, "reason": "Làm bài tập"}).json()
    cmd = fam.post(f"/requests/{request['id']}/approve", {"minutes": 20}).json()
    pending = next(c for c in fam.dget("/commands/pending").json() if c["kind"] == "grant-time")
    fam.dpost(f"/commands/{pending['id']}/ack", {"state": "received"})
    fam.dpost(f"/commands/{pending['id']}/ack", {"state": "applied"})
    fam.dpost(f"/commands/{pending['id']}/ack", {"state": "applied"})  # báo lại: không ghi trùng
    rows = [(r.type, r.subject, r.duration_sec) for r in _rows(app)]
    assert ("unlock_request", "quota", 1800) in rows
    assert rows.count(("override_granted", "quota", 1200)) == 1
    assert cmd and fam.get(f"/reports/{fam.child_id}").json()["used"] == 0  # không lẫn vào giờ dùng


def test_an_old_events_table_is_converted_in_place(tmp_path):
    engine = make_engine(f"sqlite:///{tmp_path / 'cu.db'}")
    with engine.begin() as conn:  # bảng sự kiện đúng như bản trước 21/11/2026
        conn.execute(text(
            "CREATE TABLE usage_events (id INTEGER PRIMARY KEY AUTOINCREMENT, device_id VARCHAR(32), child_id VARCHAR(32) NOT NULL, "
            "client_event_id VARCHAR(64) NOT NULL, at DATETIME NOT NULL, local_date DATE NOT NULL, kind VARCHAR(8) NOT NULL, "
            "name VARCHAR(255) NOT NULL, minutes INTEGER NOT NULL)"
        ))
        conn.execute(text(
            "INSERT INTO usage_events (child_id, client_event_id, at, local_date, kind, name, minutes) VALUES "
            "('c', 'e1', '2026-10-22 10:00:00', '2026-10-22', 'app', 'app-learn', 5), "
            "('c', 'e2', '2026-10-22 10:05:00', '2026-10-22', 'domain', 'tintuc.example', 3)"
        ))
    init_db(engine)
    init_db(engine)  # chạy lần hai không lỗi
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT type, subject, duration_sec, policy_id, ts FROM usage_events ORDER BY id")).all()
    assert [tuple(r) for r in rows] == [
        ("app_stop", "app-learn", 300, None, "2026-10-22 10:00:00"),
        ("domain_query", "tintuc.example", 180, None, "2026-10-22 10:05:00"),
    ]
