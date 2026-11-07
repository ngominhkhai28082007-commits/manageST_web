from __future__ import annotations

from .helpers import enroll, full_policy, register


def family(client):
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    return fam


TIME = {"kind": "time", "minutes": 30, "reason": "Làm bài tập"}


def test_child_asks_for_time_parent_approves_a_different_amount_and_the_command_flows(client):
    fam = family(client)
    req = fam.dpost("/requests", TIME).json()
    assert req["status"] == "pending"

    pending = fam.get("/requests", params={"childId": fam.child_id}).json()
    assert pending["total"] == 1 and pending["items"][0]["id"] == req["id"]

    approved = fam.post(f"/requests/{req['id']}/approve", {"minutes": 15, "message": "Nhớ nghỉ mắt nhé"}).json()
    assert approved["status"] == "approved" and approved["grantedMinutes"] == 15 and approved["parentMessage"] == "Nhớ nghỉ mắt nhé"

    # Trẻ thấy kết quả của mình; lệnh "cộng 15 phút" chờ máy trẻ áp dụng.
    mine = fam.dget("/requests/mine").json()
    assert mine[0]["status"] == "approved" and mine[0]["grantedMinutes"] == 15
    cmd = next(c for c in fam.dget("/commands/pending").json() if c["kind"] == "grant-time")
    assert cmd["payload"] == {"minutes": 15} and cmd["requestId"] == req["id"]
    fam.dpost(f"/commands/{cmd['id']}/ack", {"state": "applied"})
    assert fam.get(f"/policy/{fam.child_id}").json()["bonusToday"] == 15

    handled = fam.get("/requests", params={"childId": fam.child_id, "state": "handled"}).json()
    assert handled["total"] == 1


def test_only_one_pending_time_request_per_device_and_the_child_can_cancel_it(client):
    fam = family(client)
    first = fam.dpost("/requests", TIME).json()
    again = fam.dpost("/requests", TIME)
    assert again.status_code == 409
    assert fam.dpost(f"/requests/{first['id']}/cancel").json()["status"] == "cancelled"
    assert fam.dpost("/requests", TIME).status_code == 201
    # Đã hủy thì phụ huynh không duyệt được nữa.
    assert fam.post(f"/requests/{first['id']}/approve", {"minutes": 15}).status_code == 409


def test_request_validation(client):
    fam = family(client)
    for bad in (
        {"kind": "time", "minutes": 0, "reason": "x"},
        {"kind": "time", "minutes": 30},
        {"kind": "time", "reason": "x"},
        {"kind": "time", "minutes": 999, "reason": "x"},
        {"kind": "app", "minutes": 15},
        {"kind": "site"},
        {"kind": "site", "domain": "khong hop le"},
        {"kind": "khong-co"},
    ):
        assert fam.dpost("/requests", bad).status_code == 422, bad
    unknown = fam.dpost("/requests", {"kind": "app", "appId": "app-khong-co", "minutes": 15, "reason": "x"})
    assert unknown.status_code == 422


def test_app_and_site_requests_and_what_approving_them_does(client):
    fam = family(client)
    app_req = fam.dpost("/requests", {"kind": "app", "appId": "app-game-a", "minutes": 15, "reason": "Chơi cùng bạn"}).json()
    site_req = fam.dpost("/requests", {"kind": "site", "domain": "HTTPS://Game-Online.example/x"}).json()
    assert site_req["domain"] == "game-online.example"
    assert fam.dpost("/requests", {"kind": "site", "domain": "game-online.example"}).status_code == 409  # trùng yêu cầu đang chờ

    fam.post(f"/requests/{app_req['id']}/approve", {})
    fam.post(f"/requests/{site_req['id']}/approve", {})
    commands = {c["kind"]: c for c in fam.dget("/commands/pending").json()}
    assert commands["open-app"]["payload"] == {"minutes": 15, "appId": "app-game-a"}
    assert commands["open-site"]["payload"] == {"domain": "game-online.example"}

    assert "game-online.example" in fam.get(f"/policy/{fam.child_id}").json()["domains"]
    fam.dpost(f"/commands/{commands['open-site']['id']}/ack", {"state": "applied"})
    # Máy trẻ áp dụng xong thì tên miền được bỏ khỏi danh sách chặn.
    assert "game-online.example" not in fam.get(f"/policy/{fam.child_id}").json()["domains"]


def test_reject_keeps_the_message_and_makes_no_command(client):
    fam = family(client)
    req = fam.dpost("/requests", TIME).json()
    r = fam.post(f"/requests/{req['id']}/reject", {"message": "Đã khuya rồi, mai nhé."}).json()
    assert r["status"] == "rejected" and r["parentMessage"] == "Đã khuya rồi, mai nhé."
    assert not any(c["kind"] == "grant-time" for c in fam.dget("/commands/pending").json())
    assert fam.post(f"/requests/{req['id']}/reject", {}).status_code == 409  # đã xử lý rồi


def test_cannot_approve_when_the_device_is_gone(client):
    fam = family(client)
    req = fam.dpost("/requests", TIME).json()
    fam.client.delete(f"/devices/{fam.device_id}", headers=fam.parent)
    gone = fam.post(f"/requests/{req['id']}/approve", {"minutes": 15})
    assert gone.status_code == 409


# ---- Quy định 4: thu hồi đồng thuận --------------------------------------------------------


def test_revoke_request_can_only_be_confirmed_never_rejected_or_approved_like_others(client):
    fam = family(client)
    req = fam.dpost("/requests", {"kind": "revoke", "note": "Con muốn tự quản lý thời gian."}).json()
    assert fam.dpost("/requests", {"kind": "revoke"}).status_code == 409  # chỉ một yêu cầu đang chờ

    rejected = fam.post(f"/requests/{req['id']}/reject", {})
    assert rejected.status_code == 409 and "Không thể từ chối" in rejected.json()["detail"]
    assert fam.post(f"/requests/{req['id']}/approve", {}).status_code == 409
    assert fam.get("/requests", params={"childId": fam.child_id}).json()["items"][0]["status"] == "pending"


def test_confirming_a_revoke_stops_the_device_immediately(client):
    fam = family(client)
    fam.dpost("/requests", TIME)  # yêu cầu khác đang chờ của máy này
    req = fam.dpost("/requests", {"kind": "revoke"}).json()
    done = fam.post(f"/requests/{req['id']}/confirm-revoke").json()
    assert done["status"] == "confirmed"

    assert fam.get("/devices").json()[0]["status"] == "revoked"
    # Máy ngừng ghi NGAY: mọi cuộc gọi của máy sau đó đều bị từ chối.
    for call in (
        lambda: fam.dpost("/events", {"events": []}),
        lambda: fam.dpost("/events/heartbeat", {}),
        lambda: fam.dpost("/requests", TIME),
        lambda: fam.dget("/transparency"),
        lambda: fam.dget("/commands/pending"),
    ):
        assert call().status_code == 403
    # Yêu cầu còn lại của máy đó bị hủy, không còn gì chờ.
    assert fam.get("/requests", params={"childId": fam.child_id}).json()["total"] == 0
    actions = [e["action"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]]
    assert "Xác nhận thu hồi" in actions


def test_parent_can_revoke_directly_and_a_revoked_device_cannot_be_revoked_twice(client):
    fam = family(client)
    r = fam.post(f"/devices/{fam.device_id}/revoke")
    assert r.status_code == 200 and r.json()["status"] == "revoked"
    assert fam.post(f"/devices/{fam.device_id}/revoke").status_code == 409
    assert fam.dpost("/events", {"events": []}).status_code == 403


def test_a_revoked_device_cannot_keep_a_websocket_open(client):
    fam = family(client)
    fam.post(f"/devices/{fam.device_id}/revoke")
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect) as info:
        with client.websocket_connect(f"/ws/agent?token={fam.device_token}"):
            pass
    assert info.value.code == 4401


def test_parent_requests_list_orders_revoke_first_and_filters_by_kind_with_pagination(client):
    fam = family(client)
    fam.dpost("/requests", TIME)
    fam.dpost("/requests", {"kind": "site", "domain": "a.example"})
    fam.dpost("/requests", {"kind": "revoke"})
    items = fam.get("/requests", params={"childId": fam.child_id}).json()["items"]
    assert items[0]["kind"] == "revoke"
    only_site = fam.get("/requests", params={"childId": fam.child_id, "kind": "site"}).json()
    assert only_site["total"] == 1
    page = fam.get("/requests", params={"childId": fam.child_id, "pageSize": 2, "page": 2}).json()
    assert page["total"] == 3 and len(page["items"]) == 1
    assert fam.get("/requests", params={"state": "khong-co"}).status_code == 422
