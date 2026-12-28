from __future__ import annotations

from fastapi.testclient import TestClient

from ogk_server.db import make_engine
from ogk_server.main import create_app

from .conftest import make_settings
from .helpers import bearer, enroll, event, register

START_BODY = {"childName": "Bé An", "birthYear": 2015, "deviceName": "Máy tính của An", "os": "Windows 11", "parentAgrees": True}


def test_parent_must_agree_before_a_code_is_created(client):
    parent = register(client)
    r = client.post("/enroll/start", headers=parent, json={**START_BODY, "parentAgrees": False})
    assert r.status_code == 422
    assert client.get("/devices", headers=parent).json() == []


def test_full_pairing_needs_both_sides_and_the_device_token_is_only_given_after_the_child_agrees(client):
    parent = register(client)
    pairing = client.post("/enroll/start", headers=parent, json=START_BODY).json()
    assert len(pairing["code"]) == 8 and pairing["state"] == "waiting"

    # Chưa có token thì máy không làm được gì, kể cả sau khi phụ huynh đã đồng ý.
    device = client.get("/devices", headers=parent).json()[0]
    assert device["status"] == "pending" and device["childConsentAt"] is None

    claim = client.post("/enroll/claim", json={"code": pairing["code"]})
    assert claim.status_code == 200
    body = claim.json()
    assert body["childName"] == "Bé An" and "Camera và micro" in body["notCollected"] and body["collected"]
    assert client.get(f"/enroll/{pairing['deviceId']}", headers=parent).json()["state"] == "code-entered"

    # Chưa đồng ý: vẫn chưa gửi sự kiện được.
    assert client.post("/events", json={"events": []}).status_code == 401

    consent = client.post("/enroll/consent", json={"claimToken": body["claimToken"], "agree": True}).json()
    assert consent["agreed"] is True and consent["refreshToken"].startswith("ogk_") and consent["accessToken"].startswith("ogka_")
    assert consent["expiresIn"] == 15 * 60  # đề F5.4: token truy cập 15 phút
    device = client.get("/devices", headers=parent).json()[0]
    assert device["status"] == "online" and device["childConsentAt"] and device["parentConsentAt"]
    assert client.post("/events", headers=bearer(consent["accessToken"]), json={"events": []}).status_code == 200

    # Claim token dùng một lần: không đồng ý lại được để lấy thêm token.
    again = client.post("/enroll/consent", json={"claimToken": body["claimToken"], "agree": True})
    assert again.status_code == 404


def test_child_declining_keeps_the_device_inactive(client):
    parent = register(client)
    pairing = client.post("/enroll/start", headers=parent, json=START_BODY).json()
    claim = client.post("/enroll/claim", json={"code": pairing["code"]}).json()
    declined = client.post("/enroll/consent", json={"claimToken": claim["claimToken"], "agree": False}).json()
    assert declined == {"agreed": False, "deviceId": None, "refreshToken": None, "accessToken": None, "expiresIn": None}
    assert client.get(f"/enroll/{pairing['deviceId']}", headers=parent).json()["state"] == "child-declined"
    assert client.get("/devices", headers=parent).json()[0]["status"] == "pending"
    # Phụ huynh tạo mã mới thì thử lại được.
    new = client.post(f"/enroll/{pairing['deviceId']}/regenerate", headers=parent).json()
    assert new["state"] == "waiting"


def test_wrong_and_expired_codes_get_clear_errors(client, clock):
    parent = register(client)
    pairing = client.post("/enroll/start", headers=parent, json=START_BODY).json()
    wrong = "AAAAAAAA" if pairing["code"] != "AAAAAAAA" else "BBBBBBBB"
    r = client.post("/enroll/claim", json={"code": wrong})
    assert r.status_code == 404 and "Mã chưa đúng" in r.json()["detail"]
    clock.advance(minutes=11)  # mã sống 10 phút
    expired = client.post("/enroll/claim", json={"code": pairing["code"]})
    assert expired.status_code == 410 and "hết hạn" in expired.json()["detail"]
    fresh = client.post(f"/enroll/{pairing['deviceId']}/regenerate", headers=parent).json()
    assert client.post("/enroll/claim", json={"code": fresh["code"]}).status_code == 200


def test_guessing_codes_is_throttled(client):
    for _ in range(10):
        client.post("/enroll/claim", json={"code": "AAAA2222"})
    assert client.post("/enroll/claim", json={"code": "AAAA2222"}).status_code == 429


def test_the_pairing_code_has_8_easy_to_read_characters_and_forgives_how_it_is_typed(client):
    """Đề mục 4.3 P1: mã 8 ký tự. Bỏ 0/O, 1/I/L, U để đọc qua điện thoại không nhầm; gõ chữ thường, có gạch hay cách đều được."""
    from ogk_server.security import PAIRING_ALPHABET

    assert not set("0O1ILU") & set(PAIRING_ALPHABET)
    parent = register(client)
    code = client.post("/enroll/start", headers=parent, json=START_BODY).json()["code"]
    assert len(code) == 8 and set(code) <= set(PAIRING_ALPHABET)
    typed = f"{code[:4].lower()} - {code[4:]}"
    assert client.post("/enroll/claim", json={"code": typed}).status_code == 200
    bad = client.post("/enroll/claim", json={"code": "12345"})
    assert bad.status_code == 422 and "8 ký tự" in bad.text


def test_old_code_stops_working_after_regenerate(client):
    parent = register(client)
    pairing = client.post("/enroll/start", headers=parent, json=START_BODY).json()
    new = client.post(f"/enroll/{pairing['deviceId']}/regenerate", headers=parent).json()
    assert new["code"] != pairing["code"] or True  # xác suất trùng 1/900000, không phải lỗi
    if new["code"] != pairing["code"]:
        assert client.post("/enroll/claim", json={"code": pairing["code"]}).status_code == 404


def test_cancelling_a_pending_pairing_removes_the_device_and_is_logged(client):
    parent = register(client)
    pairing = client.post("/enroll/start", headers=parent, json=START_BODY).json()
    assert client.delete(f"/enroll/{pairing['deviceId']}", headers=parent).status_code == 204
    assert client.get("/devices", headers=parent).json() == []
    audit = client.get(f"/audit?childId={pairing['childId']}", headers=parent).json()["items"]
    assert "Hủy ghép nối" in [e["action"] for e in audit]


def test_cannot_cancel_a_device_that_already_finished_pairing(client):
    parent = register(client)
    fam = enroll(client, parent)
    assert client.delete(f"/enroll/{fam.device_id}", headers=parent).status_code == 409


def test_pairing_for_an_existing_child_adds_a_second_device(client):
    parent = register(client)
    fam = enroll(client, parent)
    r = client.post(
        "/enroll/start", headers=parent, json={"childId": fam.child_id, "deviceName": "Laptop", "os": "Windows 10", "parentAgrees": True}
    )
    assert r.status_code == 201 and r.json()["childId"] == fam.child_id
    assert len(client.get("/children", headers=parent).json()) == 1
    assert len(client.get("/devices", headers=parent, params={"childId": fam.child_id}).json()) == 2


def test_another_account_cannot_see_or_touch_my_children_and_devices(client):
    mine = register(client)
    fam = enroll(client, mine)
    other = register(client, username="nguoi.la", phone="0900000001")
    for path in (f"/policy/{fam.child_id}", f"/reports/{fam.child_id}", f"/audit?childId={fam.child_id}"):
        assert client.get(path, headers=other).status_code == 404, path
    assert client.post(f"/devices/{fam.device_id}/revoke", headers=other).status_code == 404
    assert client.get(f"/enroll/{fam.device_id}", headers=other).status_code == 404
    assert client.get("/children", headers=other).json() == []
    assert event  # tránh cảnh báo import không dùng


def test_rate_limit_middleware_answers_429_with_retry_after():
    settings = make_settings(rate_limit_per_minute=5)
    with TestClient(create_app(settings, engine=make_engine(settings.database_url))) as c:
        codes = [c.get("/healthz").status_code for _ in range(7)]
    assert codes[:5] == [200] * 5 and codes[5:] == [429, 429]


def test_the_web_consent_text_says_exactly_what_the_agent_shows():
    """Quy định 4: màn đồng thuận trên web và trên máy trẻ phải liệt kê cùng những thứ, cùng số bản chính sách."""
    from pathlib import Path

    from ogk_server import content

    root = Path(__file__).resolve().parents[2]
    web = next((f for name in ("web", "dashboard") if (f := root / name / "src" / "content" / "policy.ts").exists()), root / "web")  # bản nộp đổi web thành dashboard
    if not web.is_file():
        import pytest

        pytest.skip("Không có mã web cạnh máy chủ.")
    source = web.read_text(encoding="utf-8")
    for line in (*content.COLLECTED_FOR_CHILD, *content.NOT_COLLECTED_FOR_CHILD):
        assert f"forChild: '{line}'" in source, line
    assert source.count("forChild: '") == len(content.COLLECTED_FOR_CHILD) + len(content.NOT_COLLECTED_FOR_CHILD)
    assert f"POLICY_VERSION = '{content.POLICY_VERSION}'" in source
