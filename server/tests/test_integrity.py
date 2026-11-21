"""Chữ ký chính sách (đề F4.3). Vectơ mẫu dưới đây cũng có ở agent/tests/test_integrity.py: hai bên phải ký giống hệt nhau."""

from __future__ import annotations

import base64

from ogk_server import integrity

from .helpers import enroll, full_policy, register

SAMPLE_PAYLOAD = {"version": 3, "dailyQuota": {"T5": 90}, "apps": [{"id": "game", "name": "Trò chơi A"}], "notifyNewApps": True}
SAMPLE_KEY = "f1ae2898146ad979b9d18dc814b8e57ddbce75dd1bdd29ed5c1489fa084e9554"
SAMPLE_SIGNATURE = "a8894469e63173541f0bfae217a780d6f798ac78c0eed1efc8ed62b0c6d4bec4"


def test_the_shared_sample_vector() -> None:
    key = integrity.device_key("khoa-mau", "dev_mau")
    assert key.hex() == SAMPLE_KEY
    assert integrity.sign(key, SAMPLE_PAYLOAD) == SAMPLE_SIGNATURE
    assert integrity.sign(key, dict(reversed(SAMPLE_PAYLOAD.items()))) == SAMPLE_SIGNATURE  # thứ tự khóa không ảnh hưởng


def test_any_change_breaks_the_signature() -> None:
    key = bytes.fromhex(SAMPLE_KEY)
    assert integrity.verify(key, SAMPLE_PAYLOAD, SAMPLE_SIGNATURE)
    assert not integrity.verify(key, {**SAMPLE_PAYLOAD, "dailyQuota": {"T5": 900}}, SAMPLE_SIGNATURE)
    assert not integrity.verify(key, SAMPLE_PAYLOAD, None)
    assert not integrity.verify(integrity.device_key("khoa-mau", "dev_khac"), SAMPLE_PAYLOAD, SAMPLE_SIGNATURE)


def test_the_agent_gets_a_policy_it_can_verify_with_its_own_key_only(client):
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    policy = fam.dget("/policy/agent").json()
    signature = policy.pop("signature")
    key = base64.b64decode(fam.dget("/policy/agent/key").json()["policyKey"])
    assert integrity.verify(key, policy, signature)

    other = enroll(client, register(client, username="nha.khac", phone="0987654321"), device_name="Máy khác")
    other_key = base64.b64decode(other.dget("/policy/agent/key").json()["policyKey"])
    assert other_key != key and not integrity.verify(other_key, policy, signature)


def test_only_a_device_can_ask_for_its_key(client):
    fam = enroll(client, register(client))
    assert fam.get("/policy/agent/key").status_code in (401, 403)  # token của phụ huynh không dùng được
    assert client.get("/policy/agent/key").status_code == 401
