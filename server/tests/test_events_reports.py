from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select

from ogk_server.models import UsageEvent
from ogk_server.retention import purge_expired

from .conftest import START
from .helpers import enroll, event, full_policy, register


def iso(delta_minutes: int = 0, days: int = 0) -> str:
    return (START + timedelta(minutes=delta_minutes, days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def family(client):
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    return fam


def seed_today(fam):
    """Hôm nay: 50 phút Trò chơi A, 25 phút Học trực tuyến, và vài tên miền (giống số liệu mẫu của giao diện)."""
    r = fam.dpost(
        "/events",
        {
            "events": [
                event("e1", "app", "app-game-a", 50, iso(-30)),
                event("e2", "app", "app-learn", 25, iso(-20)),
                event("e3", "domain", "hoctructuyen.example", 35, iso(-20)),
                event("e4", "domain", "tintuc.example", 18, iso(-10)),
            ]
        },
    )
    assert r.json() == {"accepted": 4, "duplicates": 0, "rejected": 0}


def test_ingest_dedupes_resent_batches_and_ignores_bad_timestamps(client):
    fam = family(client)
    batch = {"events": [event("a", "app", "app-learn", 10, iso(-5)), event("b", "app", "app-learn", 5, iso(-4))]}
    assert fam.dpost("/events", batch).json()["accepted"] == 2
    # Mất mạng nên agent gửi lại cả lô: không bị đếm hai lần.
    again = fam.dpost("/events", batch).json()
    assert again == {"accepted": 0, "duplicates": 2, "rejected": 0}
    assert fam.get(f"/reports/{fam.child_id}").json()["used"] == 15

    odd = fam.dpost(
        "/events",
        {
            "events": [
                event("old", "app", "app-learn", 10, iso(days=-120)),  # quá hạn lưu 90 ngày
                event("future", "app", "app-learn", 10, iso(days=2)),  # đồng hồ máy trẻ chạy sai
                event("garbage", "app", "app-learn", 10, "không-phải-giờ"),
                event("same", "app", "app-learn", 1, iso(-1)),
                event("same", "app", "app-learn", 1, iso(-1)),  # trùng ngay trong cùng một lô
            ]
        },
    ).json()
    assert odd == {"accepted": 1, "duplicates": 1, "rejected": 3}


def test_event_validation(client):
    fam = family(client)
    bad_batches = [
        {"events": [event("x", "app", "app-learn", 0, iso())]},
        {"events": [event("x", "app", "app-learn", 5000, iso())]},
        {"events": [event("x", "noi-dung-tin-nhan", "abc", 5, iso())]},
        {"events": [{**event("x", "app", "app-learn", 5, iso()), "noiDungManHinh": "bí mật"}]},  # không nhận trường lạ
        {"events": [event(str(i), "app", "app-learn", 1, iso()) for i in range(501)]},
    ]
    for body in bad_batches:
        assert fam.dpost("/events", body).status_code == 422


def test_dashboard_numbers_match_the_sample_screens(client):
    fam = family(client)
    seed_today(fam)
    d = fam.get(f"/reports/{fam.child_id}").json()
    assert d["used"] == 75 and d["quota"] == 240 and d["remaining"] == 165  # thứ Năm: quota 4 giờ
    assert [a["name"] for a in d["topApps"]] == ["Trò chơi A", "Học trực tuyến"]
    assert d["topApps"][0]["share"] == 50 / 75
    assert [x["domain"] for x in d["topDomains"]] == ["hoctructuyen.example", "tintuc.example"]
    today = d["last7"][-1]
    assert today["label"] == "Hôm nay" and today["byGroup"] == {"Trò chơi": 50, "Học tập": 25, "Giải trí": 0, "Khác": 0}
    assert d["last7"][0]["label"] == "T6" and len(d["last30"]) == 30
    assert d["comparison"] == {"total": 75, "previous": 0}


def test_top_lists_hold_at_most_ten_entries_biggest_first(client):
    fam = family(client)
    fam.dpost(
        "/events",
        {"events": [event(f"d{i}", "domain", f"trang-{i}.example", i, iso(-5)) for i in range(1, 13)]},
    )
    d = fam.get(f"/reports/{fam.child_id}").json()
    for key in ("topDomains", "topDomains7d", "topDomains30d"):
        domains = [x["domain"] for x in d[key]]
        assert len(domains) == 10, key
        assert domains[0] == "trang-12.example" and "trang-1.example" not in domains and "trang-2.example" not in domains


def test_remaining_time_is_never_negative(client):
    fam = family(client)
    fam.dpost("/events", {"events": [event("big", "app", "app-learn", 600, iso(-5))]})
    d = fam.get(f"/reports/{fam.child_id}").json()
    assert d["used"] == 600 and d["remaining"] == 0


def test_the_childs_transparency_screen_shows_exactly_what_the_parent_sees(client):
    """Quy định 4: cùng một nguồn dữ liệu cho phụ huynh và trẻ."""
    fam = family(client)
    seed_today(fam)
    fam.dpost("/requests", {"kind": "time", "minutes": 30, "reason": "Làm bài tập"})
    parent_view = fam.get(f"/reports/{fam.child_id}").json()
    child_view = fam.dget("/transparency").json()
    for key in ("used", "quota", "remaining", "topApps", "topDomains", "topApps7d", "topDomains7d", "last7", "last30", "requests"):
        assert child_view[key] == parent_view[key], key


def test_parent_viewing_the_report_is_logged_and_the_child_can_see_it(client, clock):
    fam = family(client)
    before = fam.dget("/audit/views").json()["total"]
    fam.get(f"/reports/{fam.child_id}")
    fam.get(f"/reports/{fam.child_id}")  # tải lại ngay: chỉ ghi một lần
    views = fam.dget("/audit/views").json()
    assert views["total"] == before + 1
    assert views["items"][0]["action"] == "Xem báo cáo" and views["items"][0]["actor"] == "parent"
    # Cũng hiện trong Màn hình minh bạch.
    assert any(v["action"] == "Xem báo cáo" for v in fam.dget("/transparency").json()["parentViews"])
    clock.advance(minutes=2)
    fam.parent = fam.parent  # token vẫn còn hạn
    fam.get(f"/reports/{fam.child_id}")
    assert fam.dget("/audit/views").json()["total"] == before + 2


def test_opening_the_audit_log_is_logged_too_and_shows_up_first(client):
    fam = family(client)
    page = fam.get("/audit", params={"childId": fam.child_id}).json()
    assert page["items"][0]["action"] == "Xem nhật ký truy cập"


def test_audit_pagination_filters_and_the_child_only_sees_parent_actions_in_views(client):
    fam = family(client)
    for i in range(12):
        fam.put(f"/policy/{fam.child_id}", full_policy(reminderMinutes=i + 1))
    fam.dpost("/requests", {"kind": "time", "minutes": 15, "reason": "x"})
    page1 = fam.get("/audit", params={"childId": fam.child_id, "pageSize": 10}).json()
    assert page1["pageSize"] == 10 and len(page1["items"]) == 10 and page1["total"] > 10
    page2 = fam.get("/audit", params={"childId": fam.child_id, "pageSize": 10, "page": 2}).json()
    assert {e["id"] for e in page1["items"]}.isdisjoint({e["id"] for e in page2["items"]})
    only_child = fam.get("/audit", params={"childId": fam.child_id, "actor": "child"}).json()["items"]
    assert only_child and all(e["actor"] == "child" for e in only_child)
    assert all(e["actor"] == "parent" for e in fam.dget("/audit/views", params={"pageSize": 100}).json()["items"])
    assert fam.get("/audit", params={"childId": fam.child_id, "actor": "robot"}).status_code == 422


def test_unknown_app_is_added_as_a_new_app_for_the_parent_to_classify(client):
    fam = family(client)
    fam.dpost("/events", {"events": [event("n", "app", "ung-dung-la", 7, iso(-1))]})
    apps = fam.get(f"/policy/{fam.child_id}").json()["apps"]
    new = next(a for a in apps if a["id"] == "ung-dung-la")
    assert new["isNew"] is True and new["group"] == "Chưa phân loại" and new["rule"] == "allow"
    actions = [e["action"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]]
    assert "Phát hiện ứng dụng mới" in actions
    # Dùng lại ứng dụng đó không thêm lần nữa.
    fam.dpost("/events", {"events": [event("n2", "app", "ung-dung-la", 3, iso(0))]})
    assert sum(a["id"] == "ung-dung-la" for a in fam.get(f"/policy/{fam.child_id}").json()["apps"]) == 1


def test_delete_all_data_clears_server_side_now_and_queues_the_device_command(client):
    fam = family(client)
    seed_today(fam)
    fam.dpost("/requests", {"kind": "time", "minutes": 15, "reason": "x"})
    r = fam.client.delete(f"/children/{fam.child_id}/data", headers=fam.parent).json()
    assert r["serverDone"] is True and r["commandId"]

    d = fam.get(f"/reports/{fam.child_id}").json()
    assert d["used"] == 0 and d["topApps"] == [] and d["requests"] == []
    # Giữ lại: quota, lịch, ứng dụng, tên miền, nhật ký.
    p = fam.get(f"/policy/{fam.child_id}").json()
    assert p["dailyQuota"]["T7"] == 300 and p["domains"] == ["game-online.example"]
    audit = fam.get("/audit", params={"childId": fam.child_id, "pageSize": 100}).json()["items"]
    assert "Xóa toàn bộ dữ liệu" in [e["action"] for e in audit]
    # Trẻ thấy việc xóa trong Màn hình minh bạch.
    assert any(v["action"] == "Xóa toàn bộ dữ liệu" for v in fam.dget("/transparency").json()["parentViews"])

    cmd = next(c for c in fam.dget("/commands/pending").json() if c["kind"] == "delete-data")
    fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"})
    actions = [e["action"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 100}).json()["items"]]
    assert "Máy trẻ đã xóa dữ liệu" in actions


def test_deleting_data_for_a_child_without_a_device_still_works(client):
    parent = register(client)
    child = client.post("/children", headers=parent, json={"name": "Bé Minh", "birthYear": 2018}).json()
    r = client.delete(f"/children/{child['id']}/data", headers=parent).json()
    assert r["serverDone"] is True and r["commandId"] is None


def test_unlinking_a_device_keeps_the_childs_data(client):
    fam = family(client)
    seed_today(fam)
    assert fam.client.delete(f"/devices/{fam.device_id}", headers=fam.parent).status_code == 204
    assert fam.get("/devices").json() == []
    assert fam.get(f"/reports/{fam.child_id}").json()["used"] == 75
    assert fam.dpost("/events", {"events": []}).status_code == 401  # token đã không còn thuộc máy nào


def test_retention_purges_usage_older_than_90_days_and_says_so_in_the_audit(client, app, clock):
    fam = family(client)
    fam.dpost("/events", {"events": [event("old", "app", "app-learn", 10, iso(-5))]})
    clock.advance(days=91)  # sự kiện nay đã 91 ngày tuổi
    ctx = app.state.ctx
    with ctx.session_factory() as db:
        removed = purge_expired(db, ctx)
        db.commit()
        assert removed >= 1  # cùng lúc, nhật ký ghi lúc ghép nối cũng quá hạn (test_account_deletion có thử riêng)
        assert db.scalars(select(UsageEvent)).all() == []
    login = fam.client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).json()["token"]
    resp = fam.client.get(
        "/audit", params={"childId": fam.child_id, "pageSize": 100, "days": 365}, headers={"Authorization": f"Bearer {login}"}
    )
    assert resp.status_code == 200, resp.text
    assert "Xóa dữ liệu cũ" in [e["action"] for e in resp.json()["items"]]


def test_retention_keeps_recent_data(client, app, clock):
    fam = family(client)
    fam.dpost("/events", {"events": [event("fresh", "app", "app-learn", 10, iso(-5))]})
    clock.advance(days=30)
    ctx = app.state.ctx
    with ctx.session_factory() as db:
        assert purge_expired(db, ctx) == 0
        assert len(db.scalars(select(UsageEvent)).all()) == 1


def test_child_name_and_year_can_be_edited_and_the_child_sees_it(client):
    fam = family(client)
    r = fam.client.patch(f"/children/{fam.child_id}", headers=fam.parent, json={"name": "An Nhiên", "birthYear": 2014})
    assert r.json() == {"id": fam.child_id, "name": "An Nhiên", "birthYear": 2014}
    assert fam.client.patch(f"/children/{fam.child_id}", headers=fam.parent, json={"name": "X", "birthYear": 2099}).status_code == 422
    assert any(v["action"] == "Sửa thông tin trẻ" for v in fam.dget("/transparency").json()["parentViews"])


def test_device_goes_offline_when_heartbeats_stop_and_online_again_after_one(client, clock):
    fam = family(client)
    assert fam.get("/devices").json()[0]["status"] == "online"
    clock.advance(minutes=5)  # quá 180 giây không heartbeat
    assert fam.get("/devices").json()[0]["status"] == "offline"
    fam.dpost("/events/heartbeat", {})
    assert fam.get("/devices").json()[0]["status"] == "online"


# ---- giờ máy bị đổi (F1.5) ----------------------------------------------------------------------


def test_a_clock_change_reported_by_the_agent_is_logged_for_the_parent_and_shown_to_the_child(client):
    fam = family(client)
    change = {"at": iso(), "shiftSeconds": -3 * 3600, "source": "jump"}
    assert fam.dpost("/events/heartbeat", {"policyVersion": 0, "clockChanges": [change]}).status_code == 200

    logged = fam.get("/audit", params={"childId": fam.child_id, "actor": "system"}).json()["items"]
    [entry] = [e for e in logged if e["action"] == "Giờ máy bị đổi"]
    assert entry["detail"].startswith("Giờ máy bị chỉnh lùi 3 giờ lúc 20:30 22/10.")
    assert "không có thêm thời gian" in entry["detail"]

    # Quy định 4: phụ huynh thấy gì thì trẻ thấy nấy, cùng một dòng.
    seen_by_child = fam.dget("/transparency").json()["clockChanges"]
    assert [c["detail"] for c in seen_by_child] == [entry["detail"]]


def test_a_clock_change_found_against_server_time_says_so(client):
    fam = family(client)
    change = {"at": iso(), "shiftSeconds": 26 * 3600 + 5 * 60, "source": "server"}
    fam.dpost("/events/heartbeat", {"clockChanges": [change]})
    [detail] = [c["detail"] for c in fam.dget("/transparency").json()["clockChanges"]]
    assert detail.startswith("Giờ máy bị chỉnh tới 1 ngày 2 giờ 5 phút lúc 20:30 22/10 (phát hiện khi đối chiếu giờ máy chủ).")


def test_clock_changes_carry_nothing_but_time_and_size(client):
    fam = family(client)
    bad = [
        {"at": iso(), "shiftSeconds": 60, "source": "jump", "windowTitle": "x"},  # trường lạ: từ chối (dữ liệu tối thiểu)
        {"at": iso(), "shiftSeconds": 60, "source": "guess"},
        [{"at": iso(), "shiftSeconds": 60, "source": "jump"}] * 21,
    ]
    for body in bad:
        changes = body if isinstance(body, list) else [body]
        assert fam.dpost("/events/heartbeat", {"clockChanges": changes}).status_code == 422
    assert fam.dget("/transparency").json()["clockChanges"] == []


def test_a_heartbeat_without_clock_changes_logs_nothing(client):
    fam = family(client)
    fam.dpost("/events/heartbeat", {"policyVersion": 0})
    assert fam.dget("/transparency").json()["clockChanges"] == []


# ---- số lần bị chặn (đề F3.2) ------------------------------------------------------------------------------------


def test_blocks_are_counted_for_the_parent_and_the_child_sees_the_same_numbers(client):
    fam = family(client)
    batch = {
        "events": [
            event("b1", "blocked_app", "app-game-a", 0, iso(-30)),
            event("b2", "blocked_app", "app-game-a", 0, iso(-20)),
            event("b3", "locked", "Bạn đã dùng hết giờ hôm nay.", 0, iso(-10)),
            event("b4", "blocked_app", "app-game-a", 0, iso(days=-3)),
            event("u1", "app", "app-learn", 10, iso(-5)),
        ]
    }
    assert fam.dpost("/events", batch).json()["accepted"] == 5
    assert fam.dpost("/events", batch).json()["duplicates"] == 5  # gửi lại không đếm hai lần
    report = fam.get(f"/reports/{fam.child_id}").json()
    assert (report["blockedToday"], report["blocked7d"], report["blocked30d"]) == (3, 4, 4)
    assert report["used"] == 10  # sự kiện bị chặn không cộng vào số phút
    assert all(a["name"] != "Bạn đã dùng hết giờ hôm nay." for a in report["topDomains"])  # cũng không lẫn vào tên miền
    seen = fam.dget("/transparency").json()
    assert (seen["blockedToday"], seen["blocked7d"]) == (3, 4)

    days = fam.get("/sync/parent", params={"usageDays": 7}).json()["usage"][fam.child_id]
    assert [d["date"] for d in days] == sorted(d["date"] for d in days)
    today = days[-1]
    assert today["blocked"] == 3 and today["byApp"] == {"app-learn": 10} and today["byDomain"] == {}


def test_block_events_carry_no_minutes_and_usage_events_need_some(client):
    fam = family(client)
    for bad in (event("x", "blocked_app", "app-game-a", 5, iso()), event("y", "app", "app-learn", 0, iso()), event("z", "locked", "a", 0, iso()) | {"kind": "spy"}):
        assert fam.dpost("/events", {"events": [bad]}).status_code == 422


def test_delete_all_data_reaches_every_device_of_the_child(client):
    """Trẻ có hai máy: \"Xóa toàn bộ dữ liệu\" phải xóa trên cả hai máy, không chỉ máy đầu tiên."""
    fam = family(client)
    r = fam.post("/enroll/start", {"childId": fam.child_id, "deviceName": "Laptop của An", "os": "Windows 11", "parentAgrees": True})
    assert r.status_code == 201, r.text
    claim = client.post("/enroll/claim", json={"code": r.json()["code"]}).json()
    second = client.post("/enroll/consent", json={"claimToken": claim["claimToken"], "agree": True}).json()

    fam.client.delete(f"/children/{fam.child_id}/data", headers=fam.parent)
    for headers in (fam.device, {"Authorization": f"Bearer {second['accessToken']}"}):
        kinds = [c["kind"] for c in client.get("/commands/pending", headers=headers).json()]
        assert "delete-data" in kinds
