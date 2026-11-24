"""Ghép nối: trẻ phải đọc đủ nội dung và tự đồng ý. Không đồng ý thì không có token, không lưu gì."""

from __future__ import annotations

import httpx
import pytest

from ogk_agent.api import ServerClient
from ogk_agent.enroll import consent_text, is_agreement, pair
from ogk_agent.store import LocalStore

CLAIM = {
    "claimToken": "claim-1",
    "deviceName": "Máy tính của Na",
    "childName": "Bé Na",
    "policyVersion": "1.0",
    "collected": ["Thời gian bạn dùng máy", "Tên ứng dụng bạn đang mở"],
    "notCollected": ["Tin nhắn của bạn", "Phím bạn gõ"],
}


def server(agreed_token: str | None = "ogk_secret") -> httpx.MockTransport:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        if request.url.path == "/enroll/claim":
            return httpx.Response(200, json=CLAIM)
        body = request.read().decode()
        agree = '"agree":true' in body.replace(" ", "")
        if agree and agreed_token:
            return httpx.Response(200, json={"agreed": True, "deviceId": "dev1", "refreshToken": agreed_token, "accessToken": "ogka_acc", "expiresIn": 900})
        return httpx.Response(200, json={"agreed": False})

    transport = httpx.MockTransport(handler)
    transport.seen = seen  # type: ignore[attr-defined]
    return transport


def test_consent_text_shows_everything_collected_and_not_collected() -> None:
    text = consent_text(CLAIM)
    for item in (*CLAIM["collected"], *CLAIM["notCollected"], "Bé Na", "Máy tính của Na"):
        assert item in text
    assert "thu hồi" in text  # trẻ được nhắc là có thể rút lại


@pytest.mark.parametrize("answer", ["đồng ý", "Đồng Ý", "dong y", "  DONG Y  "])
def test_clear_agreement_is_accepted(answer: str) -> None:
    assert is_agreement(answer)


@pytest.mark.parametrize("answer", ["", "   ", "y", "ok", "không", "không đồng ý", "dong"])
def test_anything_else_is_not_agreement(answer: str) -> None:
    assert not is_agreement(answer)


async def test_child_who_agrees_gets_paired_and_token_is_saved(store: LocalStore) -> None:
    client = ServerClient("https://server", transport=server())
    assert await pair(client, store, "123456", ask=lambda claim: True) is True
    creds = store.credentials()
    assert (creds.server_url, creds.device_id, creds.token) == ("https://server", "dev1", "ogk_secret")
    assert store.state == "active"


async def test_child_sees_the_consent_content_before_deciding(store: LocalStore) -> None:
    shown: list[dict] = []
    client = ServerClient("https://server", transport=server())
    await pair(client, store, "123456", ask=lambda claim: shown.append(claim) or True)
    assert shown == [CLAIM]


async def test_child_who_declines_gets_nothing_saved_and_server_is_told(store: LocalStore) -> None:
    transport = server()
    client = ServerClient("https://server", transport=transport)
    assert await pair(client, store, "123456", ask=lambda claim: False) is False
    assert store.credentials() is None
    assert store.state == "unpaired"
    assert transport.seen == ["/enroll/claim", "/enroll/consent"]  # type: ignore[attr-defined]
