"""Trẻ có hai máy: lệnh dành cho cả trẻ (chính sách mới, cộng giờ, thưởng nhiệm vụ) phải tới cả hai máy,
và giờ thưởng chỉ được cộng một lần trên máy chủ dù cả hai máy cùng áp dụng."""

from __future__ import annotations

from .helpers import add_device, enroll, full_policy, register


def family_with_two_devices(client):  # noqa: ANN001, ANN201
    fam = enroll(client, register(client))
    return fam, add_device(fam)


def pending(client, headers: dict, kind: str) -> list[dict]:  # noqa: ANN001
    return [c for c in client.get("/commands/pending", headers=headers).json() if c["kind"] == kind]


def apply_all(client, headers: dict, kind: str) -> None:  # noqa: ANN001
    for command in pending(client, headers, kind):
        assert client.post(f"/commands/{command['id']}/ack", headers=headers, json={"state": "applied"}).status_code == 200


def test_a_new_policy_rings_every_device(client):
    fam, second = family_with_two_devices(client)
    assert fam.put(f"/policy/{fam.child_id}", full_policy()).status_code == 200
    for headers in (fam.device, second):
        assert len(pending(client, headers, "policy")) == 1


def test_extra_time_reaches_every_device_but_counts_once(client):
    fam, second = family_with_two_devices(client)
    r = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15})
    assert r.status_code == 201, r.text
    for headers in (fam.device, second):
        assert [c["payload"]["minutes"] for c in pending(client, headers, "grant-time")] == [15]
        apply_all(client, headers, "grant-time")
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 15


def test_mission_reward_reaches_every_device_but_counts_once(client):
    fam, second = family_with_two_devices(client)
    mission = fam.post(f"/children/{fam.child_id}/missions", {"title": "Dọn bàn", "minutes": 10}).json()
    assert client.post(f"/missions/{mission['id']}/done", headers=second).status_code == 200
    assert fam.post(f"/missions/{mission['id']}/approve").status_code == 200
    for headers in (second, fam.device):
        apply_all(client, headers, "grant-time")
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 10


def test_last_sync_is_the_latest_of_any_device(client, clock):
    fam, second = family_with_two_devices(client)
    before = fam.get(f"/reports/{fam.child_id}").json()["lastSyncAt"]
    clock.advance(minutes=10)  # còn trong hạn token truy cập 15 phút
    beat = client.post("/events/heartbeat", headers=second, json={"policyVersion": 0, "appVersion": "0.1"})
    assert beat.status_code == 200, beat.text
    after = fam.get(f"/reports/{fam.child_id}").json()["lastSyncAt"]
    assert after != before  # chỉ máy thứ hai vừa đồng bộ, vẫn phải thấy
    assert after == client.get("/transparency", headers=second).json()["lastSyncAt"]


def test_two_separate_grants_both_count(client):
    fam, second = family_with_two_devices(client)
    fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15})
    fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15})
    for headers in (fam.device, second):
        apply_all(client, headers, "grant-time")
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 30


def test_heartbeat_tells_each_device_what_the_other_machines_used_today(client):
    from datetime import timedelta

    from .conftest import START
    from .helpers import event

    fam, second = family_with_two_devices(client)
    at = (START - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    first_events = {"events": [event("a1", "app", "app-game-a", 30, at), event("a2", "app", "app-learn", 10, at)]}
    assert client.post("/events", headers=fam.device, json=first_events).status_code == 200
    assert client.post("/events", headers=second, json={"events": [event("b1", "app", "app-game-a", 20, at)]}).status_code == 200

    def others(headers: dict) -> dict:
        beat = client.post("/events/heartbeat", headers=headers, json={"policyVersion": 0, "appVersion": "0.1"})
        assert beat.status_code == 200, beat.text
        return beat.json()["othersToday"]

    assert others(second) == {"app-game-a": 30 * 60, "app-learn": 10 * 60}  # không lẫn giờ của chính máy này
    assert others(fam.device) == {"app-game-a": 20 * 60}


def test_a_revoked_machine_no_longer_counts_for_the_others(client):
    from datetime import timedelta

    from .conftest import START
    from .helpers import event

    fam, second = family_with_two_devices(client)
    at = (START - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert client.post("/events", headers=second, json={"events": [event("b1", "app", "app-game-a", 20, at)]}).status_code == 200
    second_id = next(d["id"] for d in fam.get(f"/devices?childId={fam.child_id}").json() if d["name"] == "Laptop của An")
    assert fam.post(f"/devices/{second_id}/revoke").status_code in (200, 204)
    beat = client.post("/events/heartbeat", headers=fam.device, json={"policyVersion": 0, "appVersion": "0.1"})
    assert beat.json()["othersToday"] == {}
