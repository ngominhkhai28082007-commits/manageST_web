"""Cổng nội bộ cho Tray UI: ai được gọi, trả về gì, và xử lý thế nào khi máy chủ báo lỗi hay thu hồi."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

from ogk_agent.agent import Agent
from ogk_agent.api import ApiError, Revoked, Unreachable
from ogk_agent.clock import Clock
from ogk_agent.config import AgentConfig
from ogk_agent.local_api import INFO_FILE, LocalApi
from ogk_agent.policy import Decision
from ogk_agent.sensors import Sample
from ogk_agent.store import LocalStore

DAYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def policy(quota: int = 120, **overrides) -> dict:  # noqa: ANN003
    data = {
        "quotaMode": "same",
        "dailyQuota": {d: quota for d in DAYS},
        "reminderMinutes": 10,
        "schedules": [],
        "apps": [
            {"id": "chrome", "name": "Chrome", "group": "Học tập", "rule": "allow"},
            {"id": "game", "name": "Game", "group": "Trò chơi", "rule": "allow"},
        ],
        "domainMode": "blocklist",
        "domains": [],
        "notifyNewApps": True,
    }
    return data | overrides


class FakeClient:
    """Máy chủ giả cho phần "trẻ nhờ Tray hỏi máy chủ"."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.error: Exception | None = None
        self.uninstall_error: Exception | None = None

    def _maybe_fail(self) -> None:
        if self.error:
            raise self.error

    async def transparency(self) -> dict:
        self.calls.append(("transparency",))
        self._maybe_fail()
        return {"used": 30, "quota": 120, "parentViews": []}

    async def my_requests(self) -> list[dict]:
        self.calls.append(("mine",))
        self._maybe_fail()
        return [{"id": "r1", "kind": "time", "status": "pending"}]

    async def create_request(self, body: dict) -> dict:
        self.calls.append(("create", body))
        self._maybe_fail()
        return {"id": "r2", "status": "pending", **body}

    async def cancel_request(self, request_id: str) -> dict:
        self.calls.append(("cancel", request_id))
        self._maybe_fail()
        return {"id": request_id, "status": "cancelled"}

    async def uninstall_self(self) -> None:
        self.calls.append(("uninstall",))
        if self.uninstall_error:
            raise self.uninstall_error

    async def uninstall_by_parent(self, password: str, totp_code: str | None) -> None:
        self.calls.append(("uninstall-by-parent", password, totp_code))
        if self.uninstall_error:
            raise self.uninstall_error


class FakeSensor:
    def sample(self) -> Sample:
        return Sample("chrome", 0)


class NoActions:
    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None: ...

    def release(self) -> None: ...


@pytest.fixture
def server() -> FakeClient:
    return FakeClient()


@pytest.fixture
def agent(store: LocalStore, server: FakeClient, clock: Clock, tmp_path: Path) -> Agent:
    from ogk_agent.actions import LogOnlyActions

    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.save_policy(1, policy())
    return Agent(AgentConfig(data_dir=tmp_path), store, server, FakeSensor(), LogOnlyActions(), clock)


@pytest.fixture
async def api(agent: Agent, tmp_path: Path):
    local = LocalApi(agent, tmp_path)
    await local.start()
    yield local
    await local.stop()


def http(api: LocalApi, **headers: str) -> httpx.AsyncClient:
    base = {"Authorization": f"Bearer {api.token}"}
    return httpx.AsyncClient(base_url=f"http://127.0.0.1:{api.port}", headers=base | headers)


# ---- ai được gọi ---------------------------------------------------------------------------------


async def test_the_port_and_secret_are_written_for_the_tray_and_removed_on_stop(agent: Agent, tmp_path: Path) -> None:
    local = LocalApi(agent, tmp_path)
    await local.start()
    info = json.loads((tmp_path / INFO_FILE).read_text(encoding="utf-8"))
    assert info == {"host": "127.0.0.1", "port": local.port, "token": local.token}
    assert len(local.token) >= 32
    await local.stop()
    assert not (tmp_path / INFO_FILE).exists()


async def test_without_the_secret_nothing_is_answered(api: LocalApi) -> None:
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{api.port}") as bare:
        assert (await bare.get("/status")).status_code == 401
        assert (await bare.post("/uninstall")).status_code == 401
    async with http(api, Authorization="Bearer nhap-bua") as wrong:
        assert (await wrong.get("/status")).status_code == 401


async def test_a_web_page_cannot_call_even_with_the_secret(api: LocalApi, agent: Agent, server: FakeClient) -> None:
    """Trình duyệt luôn gắn Origin khi trang web gọi sang địa chỉ khác; Tray UI không phải trình duyệt nên không có."""
    async with http(api, Origin="https://trang-la.example") as page:
        assert (await page.post("/uninstall")).status_code == 403
    assert agent.store.state == "active"
    assert ("uninstall",) not in server.calls


async def test_a_foreign_host_name_is_refused_against_dns_rebinding(api: LocalApi) -> None:
    async with http(api, Host="trang-la.example") as client:
        assert (await client.get("/status")).status_code == 403


async def test_unknown_paths_and_oversized_bodies_are_refused(api: LocalApi) -> None:
    async with http(api) as client:
        assert (await client.get("/khong-co")).status_code == 404
        assert (await client.post("/requests", content=b"x" * 20000)).status_code == 413


# ---- trạng thái ----------------------------------------------------------------------------------


async def test_only_a_request_with_the_secret_counts_as_the_tray_being_alive(api: LocalApi, agent: Agent) -> None:
    """Đề F5.9: agent biết biểu tượng khay đang chạy nhờ Tray hỏi nó. Chương trình lạ không có mã thì không "giả" Tray được."""
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{api.port}") as bare:
        assert (await bare.get("/status")).status_code == 401
    assert agent._tray_seen is None
    async with http(api) as client:
        await client.get("/status")
    assert agent._tray_seen is not None


async def test_status_shows_remaining_time_by_group_and_the_current_app(api: LocalApi, agent: Agent) -> None:
    agent.meter.record("chrome", 20 * 60)
    agent.meter.record("game", 10 * 60)
    agent.meter.record("la-hoac", 5 * 60)  # ứng dụng chưa có trong danh sách: nhóm "Khác"
    agent.record_sample(Sample("chrome", 0), 0)
    async with http(api) as client:
        reply = await client.get("/status")
    view = reply.json()
    assert reply.status_code == 200
    assert view["state"] == "active"
    assert view["today"] == {
        "usedMinutes": 35, "quotaMinutes": 120, "bonusMinutes": 0, "remainingMinutes": 85,
        "byGroup": {"Trò chơi": 10, "Học tập": 20, "Giải trí": 0, "Khác": 5},
    }
    assert view["decision"] == {"state": "allow", "scope": None, "reason": "", "warning": None}
    assert view["currentApp"] == "chrome"
    assert view["enforcing"] is False


async def test_status_says_why_the_child_is_reminded_or_blocked(api: LocalApi, agent: Agent) -> None:
    agent.meter.record("chrome", 115 * 60)
    async with http(api) as client:
        reminded = (await client.get("/status")).json()["decision"]
        assert (reminded["reason"], reminded["warning"]) == ("Còn 5 phút là hết giờ hôm nay.", 5)
        agent.meter.record("chrome", 5 * 60)
        grace = (await client.get("/status")).json()["decision"]
        assert (grace["state"], grace["warning"]) == ("remind", 0)  # 60 giây ân hạn để lưu bài
        agent.meter.record("chrome", 60)
        blocked = (await client.get("/status")).json()
    assert blocked["decision"] == {"state": "block", "scope": "device", "reason": "Bạn đã dùng hết giờ hôm nay.", "warning": None}
    assert blocked["today"]["remainingMinutes"] == 0


async def test_bonus_time_is_part_of_the_quota_shown(api: LocalApi, agent: Agent) -> None:
    agent.store.add_bonus(agent.clock.today().isoformat(), 30)
    async with http(api) as client:
        today = (await client.get("/status")).json()["today"]
    assert today["quotaMinutes"] == 150 and today["bonusMinutes"] == 30 and today["remainingMinutes"] == 150


async def test_status_before_the_first_policy_does_not_invent_numbers(store: LocalStore, server: FakeClient, clock: Clock, tmp_path: Path) -> None:
    store.save_credentials("http://server", "dev1", "ogk_tok")
    agent = Agent(AgentConfig(data_dir=tmp_path), store, server, FakeSensor(), NoActions(), clock)
    local = LocalApi(agent, tmp_path)
    await local.start()
    try:
        async with http(local) as client:
            today = (await client.get("/status")).json()["today"]
    finally:
        await local.stop()
    assert today["quotaMinutes"] is None and today["remainingMinutes"] is None


async def test_online_means_the_server_was_reached_recently(api: LocalApi, agent: Agent, now) -> None:
    async with http(api) as client:
        assert (await client.get("/status")).json()["online"] is False
        agent.last_sync_at = now.now  # mốc đồng bộ gần nhất; `sync_once` thật được thử ở test_agent và test_e2e
        assert (await client.get("/status")).json()["online"] is True
        now.advance(seconds=300)  # lỡ hơn hai nhịp heartbeat
        assert (await client.get("/status")).json()["online"] is False


async def test_status_of_a_revoked_device_carries_no_numbers(api: LocalApi, agent: Agent) -> None:
    agent.store.stop_managing()
    async with http(api) as client:
        view = (await client.get("/status")).json()
        assert view["state"] == "revoked" and "today" not in view
        assert (await client.get("/transparency")).status_code == 410


# ---- trẻ nhờ máy chủ qua Tray -------------------------------------------------------------------------


async def test_the_childs_requests_and_the_transparency_screen_come_from_the_server(api: LocalApi, server: FakeClient) -> None:
    async with http(api) as client:
        assert (await client.get("/transparency")).json()["used"] == 30
        assert (await client.get("/requests/mine")).json()[0]["status"] == "pending"
        made = await client.post("/requests", json={"kind": "time", "minutes": 30, "reason": " Làm bài tập "})
        assert made.status_code == 201 and made.json()["reason"] == "Làm bài tập"
        assert (await client.post("/requests/r2/cancel")).json()["status"] == "cancelled"
        assert (await client.post("/requests", json={"kind": "revoke"})).status_code == 201
    assert [c[0] for c in server.calls] == ["transparency", "mine", "create", "cancel", "create"]
    assert server.calls[4] == ("create", {"kind": "revoke"})


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "time"},
        {"kind": "time", "minutes": 30},
        {"kind": "time", "minutes": 30, "reason": "  "},
        {"kind": "time", "minutes": "30", "reason": "x"},
        {"kind": "time", "minutes": True, "reason": "x"},
        {"kind": "time", "minutes": 0, "reason": "x"},
        {"kind": "app", "minutes": 30, "appId": "game"},
        {"kind": "doi-tien"},
        [],
    ],
)
async def test_bad_requests_never_reach_the_server(api: LocalApi, server: FakeClient, body) -> None:  # noqa: ANN001
    async with http(api) as client:
        assert (await client.post("/requests", json=body)).status_code == 422
    assert server.calls == []


async def test_a_server_refusal_is_passed_to_the_child_in_words(api: LocalApi, server: FakeClient) -> None:
    server.error = ApiError(409, "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời.")
    async with http(api) as client:
        reply = await client.post("/requests", json={"kind": "time", "minutes": 15, "reason": "x"})
    assert reply.status_code == 409
    assert reply.json() == {"detail": "Bạn đang có một yêu cầu xin giờ chờ bố mẹ trả lời."}


async def test_an_unreachable_server_is_a_503_not_a_crash(api: LocalApi, server: FakeClient) -> None:
    server.error = Unreachable("mất mạng")
    async with http(api) as client:
        assert (await client.get("/transparency")).status_code == 503
        assert (await client.get("/status")).status_code == 200  # trạng thái vẫn đọc được, vì chỉ đọc sổ tay


async def test_a_revoked_answer_stops_the_agent_just_like_a_heartbeat_would(api: LocalApi, agent: Agent, server: FakeClient) -> None:
    agent.meter.record("chrome", 600)
    server.error = Revoked(403, "đã thu hồi")
    async with http(api) as client:
        reply = await client.get("/transparency")
    assert reply.status_code == 410 and reply.json()["state"] == "revoked"
    assert agent.store.state == "revoked"
    assert agent.meter.used_minutes() == 0  # dữ liệu đã thu thập bị xóa (Quy định 4)


# ---- tự gỡ -----------------------------------------------------------------------------------------


async def test_the_child_can_uninstall_and_everything_is_wiped(api: LocalApi, agent: Agent, server: FakeClient) -> None:
    agent.meter.record("chrome", 600)
    async with http(api) as client:
        reply = await client.post("/uninstall")
    assert reply.json() == {"informedServer": True}
    assert ("uninstall",) in server.calls
    assert agent.store.state == "unpaired" and agent.store.credentials() is None and agent.meter.used_minutes() == 0


async def test_uninstalling_works_even_when_the_server_cannot_be_reached(api: LocalApi, agent: Agent, server: FakeClient) -> None:
    """Trẻ gỡ được bất cứ lúc nào, kể cả khi mất mạng (Quy định 4): máy chủ không nghe được thì bố mẹ thấy máy ngoại tuyến."""
    server.uninstall_error = Unreachable("mất mạng")
    async with http(api) as client:
        reply = await client.post("/uninstall")
    assert reply.json() == {"informedServer": False}
    assert agent.store.state == "unpaired"


# ---- phụ huynh gỡ bằng mật khẩu ngay trên máy trẻ (đề F4.5) -------------------------------------------------------


async def test_the_parents_password_goes_to_the_server_and_a_yes_wipes_the_machine(api: LocalApi, agent: Agent, server: FakeClient) -> None:
    agent.meter.record("chrome", 600)
    async with http(api) as client:
        reply = await client.post("/uninstall/parent", json={"password": "matkhau123"})
    assert reply.status_code == 200
    assert ("uninstall-by-parent", "matkhau123", None) in server.calls
    assert agent.store.state == "unpaired" and agent.store.credentials() is None and agent.meter.used_minutes() == 0


@pytest.mark.parametrize(
    ("error", "status", "code"),
    [
        (ApiError(400, "Mật khẩu chưa đúng."), 400, None),
        (ApiError(400, "Nhập mã 6 số.", code="totp_required"), 400, "totp_required"),
        (ApiError(429, "Nhập sai quá nhiều lần."), 429, None),
        (Unreachable("mất mạng"), 503, None),  # không hỏi được máy chủ thì không biết mật khẩu đúng hay sai: không gỡ
    ],
)
async def test_nothing_is_removed_until_the_server_says_the_password_is_right(
    api: LocalApi, agent: Agent, server: FakeClient, error: Exception, status: int, code: str | None
) -> None:
    server.uninstall_error = error
    async with http(api) as client:
        reply = await client.post("/uninstall/parent", json={"password": "sai", "totpCode": "123456"})
    assert reply.status_code == status and reply.json().get("code") == code
    assert ("uninstall-by-parent", "sai", "123456") in server.calls
    assert agent.store.state == "active"


@pytest.mark.parametrize("body", [{}, {"password": ""}, {"password": 5}, {"password": "x" * 1001}, {"password": "x", "totpCode": 1}, {"password": "x", "la": 1}, []])
async def test_a_malformed_parent_uninstall_never_reaches_the_server(api: LocalApi, server: FakeClient, body: object) -> None:
    async with http(api) as client:
        assert (await client.post("/uninstall/parent", json=body)).status_code == 422
    assert server.calls == []


async def test_the_parents_password_is_never_written_to_the_log(api: LocalApi, server: FakeClient, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("DEBUG")
    server.uninstall_error = RuntimeError("lỗi lạ")
    async with http(api) as client:
        assert (await client.post("/uninstall/parent", json={"password": "bi-mat-cua-me"})).status_code == 500
    assert "bi-mat-cua-me" not in caplog.text


# ---- Tray gửi mẫu cảm biến (lát 4, C1) ---------------------------------------------------------------------------


async def test_the_tray_feeds_samples_to_an_agent_that_waits_for_them(store: LocalStore, server: FakeClient, clock: Clock, tmp_path: Path) -> None:
    from ogk_agent.actions import LogOnlyActions
    from ogk_agent.sensors.pushed import PushedSensor

    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.save_policy(1, policy())
    agent = Agent(AgentConfig(data_dir=tmp_path), store, server, PushedSensor(), LogOnlyActions(), clock)
    local = LocalApi(agent, tmp_path)
    await local.start()
    try:
        async with http(local) as client:
            reply = await client.post("/sample", json={"app": "chrome", "idleSeconds": 1.5, "locked": False, "path": None, "pid": None})
            assert reply.status_code == 200
            for bad in (
                {"app": "chrome", "idleSeconds": 1, "locked": False, "title": "Tin nhắn riêng"},  # trường lạ: không nhận (dữ liệu tối thiểu)
                {"app": "chrome", "idleSeconds": "1", "locked": False},
                {"app": "chrome", "idleSeconds": -1, "locked": False},
                {"app": "chrome", "idleSeconds": 1, "locked": "no"},
            ):
                assert (await client.post("/sample", json=bad)).status_code == 422, bad
        agent.record_sample(agent.sensor.sample(), 3)
        assert agent.meter.used_by_app_minutes() == {"chrome": 3 / 60}
        assert agent._tray_seen is not None  # mẫu cũng là dấu hiệu Tray đang chạy (F5.9)
    finally:
        await local.stop()


async def test_an_agent_that_samples_by_itself_tells_the_tray_to_stop_sending(api: LocalApi) -> None:
    async with http(api) as client:
        reply = await client.post("/sample", json={"app": "chrome", "idleSeconds": 0, "locked": False})
    assert reply.status_code == 409


@pytest.mark.skipif(sys.platform != "win32", reason="Chỉ chạy trên Windows")
async def test_a_real_sample_from_this_session_passes_the_real_process_check(store: LocalStore, server: FakeClient, clock: Clock, tmp_path: Path) -> None:
    """Cảm biến Windows thật -> cổng nội bộ thật -> agent kiểm mã tiến trình bằng Win32 thật: mẫu thật phải được nhận."""
    import asyncio

    from ogk_agent.actions import LogOnlyActions
    from ogk_agent.sensors.pushed import PushedSensor
    from ogk_agent.sensors.windows import WindowsSensor
    from ogk_agent.tray.client import LocalClient

    sensor = WindowsSensor()
    store.save_credentials("http://server", "dev1", "ogk_tok")
    agent = Agent(AgentConfig(data_dir=tmp_path), store, server, PushedSensor(verify=sensor.image_path), LogOnlyActions(), clock)
    local = LocalApi(agent, tmp_path)
    await local.start()
    try:
        seen = sensor.sample()
        body = {"app": seen.app, "idleSeconds": seen.idle_seconds, "locked": seen.locked, "path": seen.path, "pid": seen.pid}
        assert await asyncio.to_thread(LocalClient(tmp_path).send_sample, body) == {"ok": True}
        assert agent.sensor.sample().app == seen.app
    finally:
        await local.stop()


async def test_a_sample_is_judged_at_once_and_the_block_order_comes_back_to_the_tray(store: LocalStore, server: FakeClient, clock: Clock, tmp_path: Path) -> None:
    """Lát 4: agent (dịch vụ ở session 0) chỉ ra lệnh; lệnh về Tray ngay trong phản hồi của lần gửi mẫu, nên khóa kịp trong vài giây."""
    from ogk_agent.actions import TrayActions
    from ogk_agent.sensors.pushed import PushedSensor

    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.save_policy(1, policy(apps=[{"id": "game", "name": "Game", "group": "Trò chơi", "rule": "block"}]))
    agent = Agent(AgentConfig(data_dir=tmp_path), store, server, PushedSensor(), TrayActions(), clock)
    local = LocalApi(agent, tmp_path)
    await local.start()
    try:
        async with http(local) as client:
            reply = (await client.post("/sample", json={"app": "game", "idleSeconds": 0, "locked": False})).json()
            assert reply["enforce"] == {
                "state": "block", "scope": "app", "reason": "Bố mẹ đã chặn ứng dụng này.", "cause": "app", "app": "game", "disguised": False,
            }
            assert (await client.get("/status")).json()["enforcing"] is True
        agent.actions.release()
        assert agent.actions.order == {"state": "allow", "release": True}
    finally:
        await local.stop()
