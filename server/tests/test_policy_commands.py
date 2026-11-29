from __future__ import annotations

from sqlalchemy import select

from ogk_server.models import UsageEvent

from .helpers import bearer, enroll, full_policy, register


def family(client):
    return enroll(client, register(client))


def test_new_child_gets_a_default_policy(client):
    fam = family(client)
    p = fam.get(f"/policy/{fam.child_id}").json()
    assert p["quotaMode"] == "same" and p["dailyQuota"]["T5"] == 120 and p["version"] == 1
    assert p["bonusToday"] == 0 and p["quotaToday"] == 120  # thứ Năm


def test_saving_policy_bumps_version_writes_audit_and_queues_a_command(client):
    fam = family(client)
    r = fam.put(f"/policy/{fam.child_id}", full_policy())
    assert r.status_code == 200 and r.json()["version"] == 2
    actions = [e["action"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]]
    for expected in ("Đổi quota", "Đổi lịch tuần", "Đổi quy tắc ứng dụng", "Đổi danh sách tên miền"):
        assert expected in actions
    pending = fam.dget("/commands/pending").json()
    assert [c["kind"] for c in pending] == ["policy"]


def test_saving_the_same_policy_twice_changes_nothing(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    again = fam.put(f"/policy/{fam.child_id}", full_policy())
    assert again.json()["version"] == 2
    assert len(fam.dget("/commands/pending").json()) == 1


def test_invalid_policies_are_rejected_with_clear_reasons(client):
    fam = family(client)
    url = f"/policy/{fam.child_id}"

    over_quota = full_policy(apps=[{"id": "g", "name": "Trò chơi A", "group": "Trò chơi", "rule": "limit", "limitMinutes": 600}])
    assert "không được vượt quota" in fam.put(url, over_quota).text

    ghost = full_policy(apps=[{"id": "g", "name": "G", "group": "Trò chơi", "rule": "allow", "blockedBy": "sch-khong-co"}])
    assert "khung giờ không tồn tại" in fam.put(url, ghost).text

    same_but_unequal = full_policy(quotaMode="same")
    assert "bằng nhau" in fam.put(url, same_but_unequal).text

    bad_time = full_policy(schedules=[{"id": "s", "name": "S", "kind": "lock", "from": "25:00", "to": "07:00", "days": ["T2"]}])
    assert fam.put(url, bad_time).status_code == 422

    same_time = full_policy(schedules=[{"id": "s", "name": "S", "kind": "lock", "from": "21:00", "to": "21:00", "days": ["T2"]}])
    assert "không được giống nhau" in fam.put(url, same_time).text

    no_days = full_policy(schedules=[{"id": "s", "name": "S", "kind": "lock", "from": "21:00", "to": "07:00", "days": []}])
    assert fam.put(url, no_days).status_code == 422

    # Hai mục cùng mã: agent dùng mục đầu, nhật ký so mục sau, nên trẻ có thể không thấy đúng quy tắc đang áp dụng.
    twins = full_policy(apps=[
        {"id": "g", "name": "G", "group": "Trò chơi", "rule": "block"},
        {"id": "g", "name": "G", "group": "Trò chơi", "rule": "allow"},
    ])
    assert "Mã ứng dụng bị trùng" in fam.put(url, twins).text

    bad_domain = full_policy(domains=["khong hop le"])
    assert "Tên miền không hợp lệ" in fam.put(url, bad_domain).text

    assert fam.get(url).json()["version"] == 1  # không lần lưu hỏng nào làm đổi chính sách


def test_domains_are_normalized_and_deduplicated(client):
    fam = family(client)
    r = fam.put(f"/policy/{fam.child_id}", full_policy(domains=["HTTPS://Game-Online.example/abc", "game-online.example", "Video.example"]))
    assert r.json()["domains"] == ["game-online.example", "video.example"]


def test_agent_policy_supports_etag_so_unchanged_policy_is_not_downloaded_again(client):
    fam = family(client)
    first = fam.dget("/policy/agent")
    assert first.status_code == 200 and first.headers["etag"] == '"1"'
    cached = client.get("/policy/agent", headers={**fam.device, "If-None-Match": '"1"'})
    assert cached.status_code == 304
    fam.put(f"/policy/{fam.child_id}", full_policy())
    changed = client.get("/policy/agent", headers={**fam.device, "If-None-Match": '"1"'})
    assert changed.status_code == 200 and changed.headers["etag"] == '"2"'


def test_bonus_time_only_counts_after_the_device_applies_the_command(client):
    fam = family(client)
    before = fam.get(f"/policy/{fam.child_id}").json()["quotaToday"]
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 30}).json()
    assert cmd["state"] == "sent"
    assert fam.get(f"/policy/{fam.child_id}").json()["quotaToday"] == before  # chưa áp dụng thì chưa cộng

    assert fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "received"}).json()["state"] == "received"
    assert fam.get(f"/policy/{fam.child_id}").json()["quotaToday"] == before
    assert fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"}).json()["state"] == "applied"
    assert fam.get(f"/policy/{fam.child_id}").json()["quotaToday"] == before + 30
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 30


def test_bonus_expires_on_the_next_day(client, clock):
    fam = family(client)
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 60}).json()
    fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"})
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 60
    clock.advance(days=1)
    # Một ngày trôi qua: token đăng nhập (12 giờ) cũng hết hạn, nên đăng nhập lại.
    fam.parent = bearer(client.post("/auth/login", json={"id": "an.me", "password": "matkhau123"}).json()["token"])
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 0


def test_bonus_needs_a_valid_amount_and_an_active_device(client):
    fam = family(client)
    for bad in (0, -5, 241, "abc"):
        assert fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": bad}).status_code == 422
    client.post(f"/devices/{fam.device_id}/revoke", headers=fam.parent)
    assert fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).status_code == 409


def test_command_steps_cannot_skip_backwards_or_repeat(client):
    fam = family(client)
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    assert fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"}).status_code == 200
    again = fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"})
    assert again.status_code == 409
    back = fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "received"})
    assert back.status_code == 409
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 15  # không cộng hai lần


def test_parent_can_cancel_only_before_the_device_receives_and_retry_only_after_failure(client):
    fam = family(client)
    a = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    assert fam.post(f"/commands/{a['id']}/cancel").json()["state"] == "cancelled"

    b = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    fam.dpost(f"/commands/{b['id']}/ack", {"state": "received"})
    assert fam.post(f"/commands/{b['id']}/cancel").status_code == 409

    assert fam.post(f"/commands/{b['id']}/retry").status_code == 409  # chưa thất bại thì không gửi lại
    fam.dpost(f"/commands/{b['id']}/ack", {"state": "failed"})
    retried = fam.post(f"/commands/{b['id']}/retry").json()
    assert retried["state"] == "sent"
    assert any(c["id"] == b["id"] for c in fam.dget("/commands/pending").json())


def test_heartbeat_returns_pending_commands_and_tells_the_agent_when_its_policy_is_stale(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    hb = fam.dpost("/events/heartbeat", {"policyVersion": 1}).json()
    assert hb["latestPolicyVersion"] == 2 and hb["policyStale"] is True
    assert [c["kind"] for c in hb["commands"]] == ["policy"]
    fresh = fam.dpost("/events/heartbeat", {"policyVersion": 2}).json()
    assert fresh["policyStale"] is False


def test_command_list_for_the_parent_dashboard_shows_the_progress_of_each_command(client):
    fam = family(client)
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "received"})
    rows = fam.get("/commands", params={"childId": fam.child_id}).json()
    assert rows[0]["id"] == cmd["id"] and rows[0]["state"] == "received"


def test_a_device_cannot_ack_another_devices_command(client):
    parent = register(client)
    one = enroll(client, parent)
    two = enroll(client, parent, child_name="Bé Minh", device_name="Máy của Minh")
    cmd = one.post(f"/policy/{one.child_id}/bonus", {"minutes": 15}).json()
    assert two.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"}).status_code == 404


# ---- lệnh khẩn: khóa ngay, mở khóa (đề F4.2, mục 4.3 gạch 3) ----------------------------------------------------


def _locked(fam) -> bool:  # noqa: ANN001
    [device] = [d for d in fam.get("/devices", params={"childId": fam.child_id}).json() if d["id"] == fam.device_id]
    [synced] = [d for d in fam.get("/sync/parent").json()["devices"] if d["id"] == fam.device_id]
    assert device["parentLocked"] == synced["parentLocked"]  # dashboard và danh sách máy nói cùng một điều
    return device["parentLocked"]


def _apply(fam, command_id: str) -> None:  # noqa: ANN001
    assert fam.dpost(f"/commands/{command_id}/ack", {"state": "received"}).status_code == 200
    assert fam.dpost(f"/commands/{command_id}/ack", {"state": "applied"}).status_code == 200


def test_lock_now_reaches_the_device_and_counts_as_locked_only_once_the_device_applies_it(client):
    fam = family(client)
    lock = fam.post(f"/devices/{fam.device_id}/lock")
    assert lock.status_code == 201 and lock.json()["kind"] == "lock-now"
    assert [c["kind"] for c in fam.dget("/commands/pending").json()] == ["lock-now"]
    assert _locked(fam) is False  # máy chưa áp dụng thì chưa nói là đang khóa
    _apply(fam, lock.json()["id"])
    assert _locked(fam) is True

    unlock = fam.post(f"/devices/{fam.device_id}/unlock").json()
    assert unlock["kind"] == "unlock"
    _apply(fam, unlock["id"])
    assert _locked(fam) is False


def test_the_child_sees_every_lock_and_unlock_in_the_log(client):
    fam = family(client)
    fam.post(f"/devices/{fam.device_id}/lock")
    fam.post(f"/devices/{fam.device_id}/unlock")
    seen = [v["action"] for v in fam.dget("/transparency").json()["parentViews"]]
    assert "Khóa máy ngay" in seen and "Mở khóa máy" in seen


def test_a_revoked_device_cannot_be_locked_and_is_no_longer_counted_as_locked(client):
    fam = family(client)
    lock = fam.post(f"/devices/{fam.device_id}/lock").json()
    _apply(fam, lock["id"])
    assert fam.post(f"/devices/{fam.device_id}/revoke").status_code == 200
    assert _locked(fam) is False
    assert fam.post(f"/devices/{fam.device_id}/lock").status_code == 409


def test_a_parent_cannot_lock_someone_elses_device(client):
    fam = family(client)
    other = register(client, username="nguoi.khac", phone="0987654321")
    assert client.post(f"/devices/{fam.device_id}/lock", headers=other).status_code == 404
    assert fam.dget("/commands/pending").json() == []


# ---- tạm nghỉ của phụ huynh 2 giờ (đề F4, điểm cộng) ---------------------------------------------------------


def _paused_until(fam) -> str | None:  # noqa: ANN001
    [device] = [d for d in fam.get("/devices", params={"childId": fam.child_id}).json() if d["id"] == fam.device_id]
    [synced] = [d for d in fam.dget("/sync/device").json()["devices"] if d["id"] == fam.device_id]
    assert (device["pausedUntil"] is None) == ("pausedUntil" not in synced)  # trẻ thấy đúng điều phụ huynh thấy
    return synced.get("pausedUntil")


def test_a_two_hour_pause_starts_when_the_device_applies_it_and_ends_by_itself(client, clock):
    fam = family(client)
    pause = fam.post(f"/devices/{fam.device_id}/pause")
    assert pause.status_code == 201 and pause.json()["kind"] == "pause" and pause.json()["payload"] == {"minutes": 120}
    assert _paused_until(fam) is None  # máy chưa áp dụng thì chưa nói là đang tạm nghỉ
    _apply(fam, pause.json()["id"])
    assert _paused_until(fam) == "2026-10-22T22:30:00"  # giờ Việt Nam, 2 giờ sau lúc máy áp dụng
    clock.advance(minutes=121)  # token máy (15 phút) đã hết hạn: xem bằng tài khoản phụ huynh
    [device] = [d for d in fam.get("/sync/parent").json()["devices"] if d["id"] == fam.device_id]
    assert "pausedUntil" not in device


def test_ending_the_pause_early_and_both_steps_are_in_the_childs_log(client, app):
    fam = family(client)
    _apply(fam, fam.post(f"/devices/{fam.device_id}/pause").json()["id"])
    _apply(fam, fam.post(f"/devices/{fam.device_id}/resume").json()["id"])
    assert _paused_until(fam) is None
    seen = [v["action"] for v in fam.dget("/transparency").json()["parentViews"]]
    assert "Tạm nghỉ kiểm soát 2 giờ" in seen and "Kết thúc tạm nghỉ" in seen
    with app.state.ctx.session_factory() as db:  # đề F3.1: phụ huynh cho vượt quy tắc là một sự kiện override_granted
        granted = db.execute(select(UsageEvent.subject, UsageEvent.duration_sec).where(UsageEvent.type == "override_granted")).all()
    assert [tuple(g) for g in granted] == [("device", 7200)]


def test_a_parent_cannot_pause_someone_elses_device(client):
    fam = family(client)
    other = register(client, username="nguoi.khac", phone="0987654321")
    assert client.post(f"/devices/{fam.device_id}/pause", headers=other).status_code == 404
    assert fam.dget("/commands/pending").json() == []


# ---- mã băm tệp chương trình (đề F2.1) ------------------------------------------------------------------------

H1, H2, H3 = "a" * 64, "b" * 64, "c" * 64


def _apps(fam) -> dict:  # noqa: ANN001
    return {a["id"]: a for a in fam.dget("/policy/agent").json()["apps"]}


def test_the_server_learns_each_programs_fingerprint_from_the_heartbeat(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    before = fam.dget("/policy/agent").json()["version"]
    reply = fam.dpost("/events/heartbeat", {"policyVersion": before, "appHashes": [{"app": "game", "sha256": H1}, {"app": "lahoac", "sha256": H2}]}).json()
    assert reply["policyStale"] is True  # chính sách vừa đổi: agent tải lại ngay trong lần đồng bộ này
    apps = _apps(fam)
    assert apps["game"]["sha256"] == [H1]
    assert apps["lahoac"]["isNew"] is True and apps["lahoac"]["sha256"] == [H2]  # chưa có thì thêm như ứng dụng mới


def test_a_fingerprint_belongs_to_one_app_and_each_app_keeps_the_latest_ten(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    fam.dpost("/events/heartbeat", {"appHashes": [{"app": "game", "sha256": H1}]})
    fam.dpost("/events/heartbeat", {"appHashes": [{"app": "khac", "sha256": H1}]})  # cùng tệp, tên khác: vẫn thuộc "game"
    assert "khac" not in _apps(fam)
    hashes = [f"{i:064x}" for i in range(12)]
    fam.dpost("/events/heartbeat", {"appHashes": [{"app": "game", "sha256": h} for h in hashes]})
    assert _apps(fam)["game"]["sha256"] == hashes[-10:]


def test_saving_from_a_stale_dashboard_never_drops_learned_fingerprints(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    stale = fam.get(f"/policy/{fam.child_id}").json()  # phụ huynh mở trang khi chưa có mã băm nào
    fam.dpost("/events/heartbeat", {"appHashes": [{"app": "app-game-a", "sha256": H3}]})
    body = {k: v for k, v in stale.items() if k not in ("version", "bonusToday", "quotaToday")}
    body["apps"] = [a | {"sha256": [H1]} if a["id"] == "app-game-a" else a for a in body["apps"]]  # web gửi mã sai cũng bị bỏ qua
    assert fam.put(f"/policy/{fam.child_id}", body).status_code == 200
    assert _apps(fam)["app-game-a"]["sha256"] == [H3]
    actions = [e["action"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]]
    assert actions.count("Đổi quy tắc ứng dụng") == 1  # chỉ lần lưu đầu; mã băm không làm thành "thay đổi" của phụ huynh


def test_fingerprints_must_be_real_sha256(client):
    fam = family(client)
    assert fam.dpost("/events/heartbeat", {"appHashes": [{"app": "game", "sha256": "xyz"}]}).status_code == 422
    assert fam.dpost("/events/heartbeat", {"appHashes": [{"app": "game", "sha256": "A" * 64}]}).status_code == 422
