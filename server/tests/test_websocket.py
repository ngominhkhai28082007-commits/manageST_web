from __future__ import annotations

import pytest
from starlette.websockets import WebSocketDisconnect

from .helpers import enroll, register


def test_agent_socket_rejects_missing_and_parent_tokens(client):
    parent = register(client)
    for url in ("/ws/agent", "/ws/agent?token=ogk_khong-phai-token", f"/ws/agent?token={parent['Authorization'].split()[1]}"):
        with pytest.raises(WebSocketDisconnect) as info:
            with client.websocket_connect(url):
                pass
        assert info.value.code == 4401


def test_agent_socket_answers_ping(client):
    fam = enroll(client, register(client))
    with client.websocket_connect(f"/ws/agent?token={fam.device_token}") as ws:
        ws.send_text("ping")
        assert ws.receive_text() == "pong"


def test_urgent_command_is_pushed_without_waiting_for_the_heartbeat(client):
    fam = enroll(client, register(client))
    with client.websocket_connect(f"/ws/agent?token={fam.device_token}") as ws:
        cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
        message = ws.receive_json()
        assert message == {"type": "command", "commandId": cmd["id"], "kind": "grant-time"}
    # Kênh chỉ là chuông báo: nội dung lệnh vẫn lấy qua HTTPS có kiểm tra quyền.
    assert [c["id"] for c in fam.dget("/commands/pending").json()] == [cmd["id"]]


def test_commands_still_wait_in_the_database_when_the_device_is_not_connected(client):
    fam = enroll(client, register(client))
    cmd = fam.post(f"/policy/{fam.child_id}/bonus", {"minutes": 15}).json()
    hb = fam.dpost("/events/heartbeat", {}).json()
    assert [c["id"] for c in hb["commands"]] == [cmd["id"]]


def test_agent_is_rung_the_moment_the_device_stops_being_managed(client):
    """Thu hồi không tạo lệnh chờ. Không có chuông thì agent chỉ biết ở heartbeat kế tiếp, tức còn ghi thêm tới 60 giây (Quy định 4)."""
    fam = enroll(client, register(client))
    with client.websocket_connect(f"/ws/agent?token={fam.device_token}") as ws:
        request = fam.dpost("/requests", {"kind": "revoke"}).json()
        fam.post(f"/requests/{request['id']}/confirm-revoke")
        assert ws.receive_json() == {"type": "revoked"}
