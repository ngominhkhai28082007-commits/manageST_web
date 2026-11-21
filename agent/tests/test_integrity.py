"""Chữ ký chính sách (đề F4.3). Vectơ mẫu này cũng có ở server/tests/test_integrity.py: hai bên phải ký giống hệt nhau,
không thì agent sẽ từ chối mọi chính sách thật."""

from __future__ import annotations

from ogk_agent import integrity

SAMPLE_PAYLOAD = {"version": 3, "dailyQuota": {"T5": 90}, "apps": [{"id": "game", "name": "Trò chơi A"}], "notifyNewApps": True}
SAMPLE_KEY = bytes.fromhex("f1ae2898146ad979b9d18dc814b8e57ddbce75dd1bdd29ed5c1489fa084e9554")
SAMPLE_SIGNATURE = "a8894469e63173541f0bfae217a780d6f798ac78c0eed1efc8ed62b0c6d4bec4"


def test_the_agent_signs_the_shared_sample_exactly_like_the_server() -> None:
    assert integrity.sign(SAMPLE_KEY, SAMPLE_PAYLOAD) == SAMPLE_SIGNATURE


def test_a_changed_or_missing_signature_is_refused() -> None:
    assert integrity.verify(SAMPLE_KEY, SAMPLE_PAYLOAD, SAMPLE_SIGNATURE)
    assert not integrity.verify(SAMPLE_KEY, {**SAMPLE_PAYLOAD, "version": 4}, SAMPLE_SIGNATURE)
    assert not integrity.verify(SAMPLE_KEY, SAMPLE_PAYLOAD, None)
    assert not integrity.verify(SAMPLE_KEY, SAMPLE_PAYLOAD, SAMPLE_SIGNATURE.upper())
