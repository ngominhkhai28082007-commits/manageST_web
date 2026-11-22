from __future__ import annotations

from .helpers import enroll, event, register


def _usage_event(fam, event_id: str, kind: str, name: str, minutes: int) -> None:
    r = fam.dpost("/events", {"events": [event(event_id, kind, name, minutes, "2026-10-22T13:00:00Z")]})
    assert r.status_code == 200, r.text


def test_parent_snapshot_has_the_shape_the_web_expects(client):
    fam = enroll(client, register(client))
    _usage_event(fam, "e1", "app", "app-game-a", 25)
    _usage_event(fam, "e2", "domain", "game-online.example", 10)

    state = fam.get("/sync/parent").json()

    assert state["version"] == 1
    assert state["now"] == "2026-10-22T20:30:00"  # giờ địa phương Việt Nam, không có chữ Z
    assert state["sessionUser"] == "an.me"
    assert state["accounts"] == [{"phone": "0912345678", "username": "an.me", "displayName": "an.me"}]
    assert [c["name"] for c in state["children"]] == ["Bé An"]
    device = state["devices"][0]
    assert device["status"] == "online" and device["consent"].keys() == {"parentAt", "childAt"}
    assert state["policies"][fam.child_id]["bonusToday"] == 0
    assert state["usage"][fam.child_id] == [
        {"date": "2026-10-22", "byApp": {"app-game-a": 25}, "byDomain": {"game-online.example": 10}}
    ]
    assert "pairing" in state and state["pairing"]["state"] == "child-agreed"


def test_empty_account_gets_an_empty_but_valid_snapshot(client):
    parent = register(client)
    state = client.get("/sync/parent", headers=parent).json()
    assert state["children"] == [] and state["devices"] == [] and state["selectedChildId"] == ""
    assert "pairing" not in state


def test_snapshot_needs_the_right_kind_of_token(client):
    fam = enroll(client, register(client))
    client.cookies.clear()  # không token, không cookie phiên (đăng ký vừa đặt cookie)
    assert client.get("/sync/parent").status_code == 401
    assert client.get("/sync/parent", headers=fam.device).status_code == 401  # token máy trẻ không mở được dữ liệu phụ huynh
    assert client.get("/sync/device", headers=fam.parent).status_code == 401  # và ngược lại


def test_parent_snapshot_only_carries_seven_days_unless_asked(client):
    fam = enroll(client, register(client))
    r = fam.dpost("/events", {"events": [event("old", "app", "app-learn", 40, "2026-10-05T03:00:00Z")]})  # 17 ngày trước
    assert r.json()["accepted"] == 1
    assert fam.get("/sync/parent").json()["usage"][fam.child_id] == []
    wide = fam.get("/sync/parent", params={"usageDays": 30}).json()
    assert [d["date"] for d in wide["usage"][fam.child_id]] == ["2026-10-05"]


def test_child_sees_the_same_numbers_as_the_parent(client):
    fam = enroll(client, register(client))
    _usage_event(fam, "e1", "app", "app-game-a", 25)
    parent = fam.get("/sync/parent", params={"usageDays": 30}).json()
    child = fam.dget("/sync/device").json()

    assert child["usage"] == parent["usage"]
    assert child["policies"] == parent["policies"]
    assert child["accounts"] == [] and "sessionUser" not in child and "pairing" not in child
    assert [d["id"] for d in child["devices"]] == [fam.device_id]


def test_commands_and_requests_are_flattened_for_the_web(client):
    fam = enroll(client, register(client))
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    sent = fam.dpost("/requests", {"kind": "time", "minutes": 30, "reason": "Làm bài tập"}).json()

    state = fam.get("/sync/parent").json()
    assert {"id": cmd["id"], "deviceId": fam.device_id, "kind": "grant-time", "state": "sent", "minutes": 15}.items() <= state["commands"][0].items()
    request = next(r for r in state["requests"] if r["id"] == sent["id"])
    assert request["status"] == "pending" and request["minutes"] == 30 and "decidedAt" not in request  # trường rỗng bị bỏ


def test_child_can_uninstall_and_is_cut_off_at_once(client):
    fam = enroll(client, register(client))
    assert fam.dpost("/devices/self/uninstall").status_code == 204
    assert fam.get("/sync/parent").json()["devices"][0]["status"] == "uninstalled"
    # Máy đã gỡ vẫn đọc được trạng thái của chính nó (để hiện đúng màn "đã gỡ"), nhưng không ghi được gì nữa.
    assert fam.dget("/sync/device").json()["devices"][0]["status"] == "uninstalled"
    assert fam.dpost("/events", {"events": []}).status_code == 403
    assert fam.dpost("/events/heartbeat", {}).status_code == 403
    assert fam.dpost("/requests", {"kind": "time", "minutes": 10, "reason": "x"}).status_code == 403
    actions = [e["action"] for e in fam.get("/sync/parent").json()["audit"]]
    assert "Gỡ app" in actions
