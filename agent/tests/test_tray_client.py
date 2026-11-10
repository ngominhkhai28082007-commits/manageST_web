"""Tray gọi agent: đọc cổng và mã từ file, gửi đúng mã, đổi lỗi thành câu trẻ đọc được, và nói chuyện thật với cổng nội bộ."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx
import pytest

from ogk_agent.actions import LogOnlyActions
from ogk_agent.agent import Agent
from ogk_agent.config import AgentConfig
from ogk_agent.local_api import INFO_FILE, LocalApi
from ogk_agent.tray.client import AgentError, AgentUnavailable, LocalClient

from .test_local_api import FakeClient, FakeSensor, policy


def write_info(directory: Path, port: int = 4242, token: str = "bi-mat") -> None:
    (directory / INFO_FILE).write_text(json.dumps({"host": "127.0.0.1", "port": port, "token": token}), encoding="utf-8")


def test_without_the_info_file_the_agent_counts_as_not_running(tmp_path: Path) -> None:
    with pytest.raises(AgentUnavailable):
        LocalClient(tmp_path).status()


def test_a_broken_info_file_counts_as_not_running(tmp_path: Path) -> None:
    (tmp_path / INFO_FILE).write_text("{nửa chừng", encoding="utf-8")
    with pytest.raises(AgentUnavailable):
        LocalClient(tmp_path).status()


def test_it_sends_the_secret_and_the_right_request(tmp_path: Path) -> None:
    write_info(tmp_path)
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"ok": True})

    client = LocalClient(tmp_path, transport=httpx.MockTransport(handler))
    client.request_time(30, "Làm bài tập")
    client.cancel_request("r9")
    client.uninstall()
    assert [(r.method, r.url.path) for r in seen] == [("POST", "/requests"), ("POST", "/requests/r9/cancel"), ("POST", "/uninstall")]
    assert all(r.headers["authorization"] == "Bearer bi-mat" for r in seen)
    assert json.loads(seen[0].content) == {"kind": "time", "minutes": 30, "reason": "Làm bài tập"}
    assert str(seen[0].url.host) == "127.0.0.1" and seen[0].url.port == 4242


def test_the_agents_words_reach_the_child(tmp_path: Path) -> None:
    write_info(tmp_path)
    reply = httpx.Response(409, json={"detail": "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời."})
    client = LocalClient(tmp_path, transport=httpx.MockTransport(lambda _r: reply))
    with pytest.raises(AgentError) as caught:
        client.request_time(15, "x")
    assert caught.value.status == 409 and "chờ bố mẹ" in caught.value.detail and not caught.value.stopped


def test_a_stopped_device_is_told_apart_from_other_errors(tmp_path: Path) -> None:
    write_info(tmp_path)
    client = LocalClient(tmp_path, transport=httpx.MockTransport(lambda _r: httpx.Response(410, json={"detail": "Máy này đã ngừng được quản lý."})))
    with pytest.raises(AgentError) as caught:
        client.transparency()
    assert caught.value.stopped


def test_a_dead_port_counts_as_not_running(tmp_path: Path) -> None:
    write_info(tmp_path, port=1)  # không ai nghe ở cổng này
    with pytest.raises(AgentUnavailable):
        LocalClient(tmp_path, timeout=2).status()


async def test_the_real_client_talks_to_the_real_local_port(tmp_path: Path, store, clock) -> None:  # noqa: ANN001
    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.save_policy(1, policy())
    agent = Agent(AgentConfig(data_dir=tmp_path), store, FakeClient(), FakeSensor(), LogOnlyActions(), clock)
    api = LocalApi(agent, tmp_path)
    await api.start()
    try:
        client = LocalClient(tmp_path)
        status = await asyncio.to_thread(client.status)
        assert status["today"]["quotaMinutes"] == 120 and status["state"] == "active"
        assert (await asyncio.to_thread(client.transparency))["quota"] == 120
        made = await asyncio.to_thread(client.request_time, 15, "Chưa xong bài học")
        assert made["status"] == "pending"
        with pytest.raises(AgentError) as bad:
            await asyncio.to_thread(client.request_time, 0, "x")
        assert bad.value.status == 422
    finally:
        await api.stop()
