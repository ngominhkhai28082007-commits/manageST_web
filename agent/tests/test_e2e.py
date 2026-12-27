"""Agent thật nói chuyện với OGK-Server thật qua mạng (HTTP và WebSocket), với phụ huynh thao tác bằng chính API của web.

Cần máy chủ cài cùng môi trường: `uv pip install -e ../server`. Không có thì các test này tự bỏ qua."""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import httpx
import pytest

pytest.importorskip("ogk_server")
import uvicorn  # noqa: E402
from ogk_server.clock import Clock as ServerClock  # noqa: E402
from ogk_server.config import Settings  # noqa: E402
from ogk_server.db import make_engine  # noqa: E402
from ogk_server.main import create_app  # noqa: E402

from ogk_agent.actions import LogOnlyActions  # noqa: E402
from ogk_agent.agent import Agent  # noqa: E402
from ogk_agent.api import Revoked, ServerClient  # noqa: E402
from ogk_agent.chime import listen  # noqa: E402
from ogk_agent.clock import Clock, parse_iso, utcnow  # noqa: E402
from ogk_agent.config import AgentConfig  # noqa: E402
from ogk_agent.enroll import pair  # noqa: E402
from ogk_agent.local_api import LocalApi  # noqa: E402
from ogk_agent.sensors import Sample  # noqa: E402
from ogk_agent.store import LocalStore  # noqa: E402
from ogk_agent.tray.client import AgentError, LocalClient  # noqa: E402

TZ = "Asia/Ho_Chi_Minh"


class LiveServer:
    """OGK-Server thật, chạy trong một luồng riêng, trên một cổng trống, với cơ sở dữ liệu tạm."""

    def __init__(self, db_path: Path, tls: str | None = None) -> None:
        """`tls`: tên chứng chỉ trong tests/tls (ví dụ "may-chu") để chạy HTTPS như khi chạy thật."""
        self._scheme = "https" if tls else "http"
        certs = Path(__file__).parent / "tls"
        ssl_files = {"ssl_certfile": str(certs / f"{tls}.pem"), "ssl_keyfile": str(certs / f"{tls}.key")} if tls else {}
        settings = Settings(
            database_url=f"sqlite:///{db_path}", secret_key="e2e-secret-key-e2e-secret-key-0123456789", dev_mode=True,
            run_background_jobs=False, rate_limit_per_minute=0,
        )
        app = create_app(settings, ServerClock(settings.timezone), make_engine(settings.database_url))
        self._server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", **ssl_files))
        self._thread = threading.Thread(target=self._server.run, daemon=True)

    def start(self) -> str:
        self._thread.start()
        deadline = time.monotonic() + 10
        while not self._server.started:
            assert time.monotonic() < deadline, "máy chủ không khởi động được"
            time.sleep(0.02)
        return f"{self._scheme}://127.0.0.1:{self._server.servers[0].sockets[0].getsockname()[1]}"

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=10)


class IdleSensor:
    def sample(self) -> Sample:
        return Sample("chrome", 0)


@dataclass
class World:
    base: str
    parent: httpx.Client  # phụ huynh, đã đăng nhập
    child_id: str
    agent: Agent
    store: LocalStore
    client: ServerClient

    def usage_today(self) -> dict[str, int]:
        state = self.parent.get("/sync/parent", params={"usageDays": 1}).json()
        days = state["usage"].get(self.child_id, [])
        return days[-1]["byApp"] if days else {}


@pytest.fixture
def live(tmp_path: Path) -> Iterator[str]:
    server = LiveServer(tmp_path / "server.db")
    yield server.start()
    server.stop()


@pytest.fixture
async def world(live: str, tmp_path: Path) -> World:
    parent = httpx.Client(base_url=live, timeout=10)
    token = parent.post("/auth/register", json={"phone": "0912345678", "username": "an.me", "password": "matkhau123"}).json()["token"]
    parent.headers["Authorization"] = f"Bearer {token}"
    pairing = parent.post(
        "/enroll/start",
        json={"childName": "Bé An", "birthYear": 2015, "deviceName": "Máy của An", "os": "Windows 11", "parentAgrees": True},
    ).json()

    store = LocalStore(tmp_path / "agent.db")
    client = ServerClient(live)
    assert await pair(client, store, pairing["code"], ask=lambda claim: True)
    client = ServerClient(live, store.credentials().token)
    agent = Agent(AgentConfig(data_dir=tmp_path, timezone=TZ), store, client, IdleSensor(), LogOnlyActions(), Clock(TZ))
    yield World(live, parent, pairing["childId"], agent, store, client)
    await client.aclose()
    store.close()
    parent.close()


async def test_pairing_then_first_sync_downloads_the_parents_policy(world: World) -> None:
    assert await world.agent.sync_once() is True
    server_policy = world.parent.get(f"/policy/{world.child_id}").json()
    assert world.store.policy_version() == server_policy["version"]
    assert world.store.policy()["dailyQuota"] == server_policy["dailyQuota"]
    devices = world.parent.get("/sync/parent").json()["devices"]
    assert devices[0]["status"] == "online"


async def test_a_hand_edited_policy_in_the_notebook_is_caught_and_replaced_by_the_signed_one(world: World) -> None:
    """Đề F4.3 với máy chủ thật: chính sách tới máy kèm chữ ký; sửa tay sổ tay thì agent không dùng, đồng bộ là có lại bản đúng."""
    await world.agent.sync_once()
    signed = world.store.policy()
    world.store.save_policy(world.store.policy_version(), signed | {"dailyQuota": dict.fromkeys(signed["dailyQuota"], 1440)}, world.store.policy_signature())
    assert world.agent.decide("chrome").state == "block"
    assert await world.agent.sync_once() is True
    assert world.store.policy() == signed and world.agent.decide("chrome").state != "block"


@pytest.mark.filterwarnings("ignore:ssl.TLSVersion.TLSv1_1 is deprecated:DeprecationWarning")  # cố ý dùng bản cũ để thử bị từ chối
async def test_over_https_the_agent_pairs_with_a_pinned_certificate_and_keeps_using_it(tmp_path: Path) -> None:
    """E1, đề F5.3: máy chủ thật chạy TLS. Ghép nối ghim chứng chỉ, đồng bộ và kênh chuông dùng đúng chứng chỉ đó;
    máy chủ chỉ nói TLS 1.2 trở lên."""
    import ssl

    from ogk_agent.tls import pinned_context

    server = LiveServer(tmp_path / "server.db", tls="may-chu")
    base = server.start()
    pem = (Path(__file__).parent / "tls" / "may-chu.pem").read_text(encoding="ascii")
    try:
        parent = httpx.Client(base_url=base, timeout=10, verify=pinned_context(pem))
        token = parent.post("/auth/register", json={"phone": "0912345678", "username": "an.me", "password": "matkhau123"}).json()["token"]
        parent.headers["Authorization"] = f"Bearer {token}"
        pairing = parent.post(
            "/enroll/start",
            json={"childName": "Bé An", "birthYear": 2015, "deviceName": "Máy của An", "os": "Windows 11", "parentAgrees": True},
        ).json()
        store = LocalStore(tmp_path / "agent.db")
        enroll_client = ServerClient(base, server_cert=pem)
        assert await pair(enroll_client, store, pairing["code"], ask=lambda claim: True)
        await enroll_client.aclose()
        credentials = store.credentials()
        assert credentials.server_cert == pem

        client = ServerClient(credentials.server_url, credentials.token, server_cert=credentials.server_cert)
        agent = Agent(AgentConfig(data_dir=tmp_path, timezone=TZ), store, client, IdleSensor(), LogOnlyActions(), Clock(TZ))
        agent.meter.record("chrome", 120)
        assert await agent.sync_once()
        days = parent.get("/sync/parent", params={"usageDays": 1}).json()["usage"][pairing["childId"]]
        assert days[-1]["byApp"] == {"chrome": 2}

        wake, stop = asyncio.Event(), asyncio.Event()
        bell = asyncio.create_task(listen(credentials.server_url, client.access_token, wake, stop, ssl_context=pinned_context(pem), retry_first=0.1))
        await asyncio.sleep(0.5)  # chờ kênh chuông nối xong qua wss
        devices = parent.get("/devices", params={"childId": pairing["childId"]}).json()
        parent.post(f"/devices/{devices[0]['id']}/lock")
        await asyncio.wait_for(wake.wait(), 5)  # chuông reo qua kênh TLS đã ghim
        stop.set()
        await asyncio.wait_for(bell, 5)
        await client.aclose()
        store.close()
        parent.close()

        old = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        old.load_verify_locations(cadata=pem)
        old.set_ciphers("DEFAULT:@SECLEVEL=0")  # để chính bên hỏi chịu nói TLS 1.1: máy chủ phải là bên từ chối
        old.minimum_version = old.maximum_version = ssl.TLSVersion.TLSv1_1
        with pytest.raises((ssl.SSLError, ConnectionResetError)):  # máy chủ từ chối bắt tay, hoặc cắt kết nối
            await asyncio.open_connection("127.0.0.1", int(base.rsplit(":", 1)[1]), ssl=old, server_hostname="127.0.0.1")
        reader, writer = await asyncio.open_connection("127.0.0.1", int(base.rsplit(":", 1)[1]), ssl=pinned_context(pem), server_hostname="127.0.0.1")
        assert writer.get_extra_info("ssl_object").version() in ("TLSv1.2", "TLSv1.3")
        writer.close()
    finally:
        server.stop()


async def test_a_stale_access_token_is_swapped_for_a_new_one_and_only_the_refresh_token_is_stored(world: World, tmp_path: Path) -> None:
    """E2, đề F5.4: token truy cập 15 phút chỉ ở trong bộ nhớ; máy chủ từ chối token cũ thì agent tự xin token mới và làm tiếp."""
    import sqlite3

    await world.agent.sync_once()
    world.client.use_access("ogka_cu-hoac-gia", 900)  # như token đã hết hạn mà agent tưởng còn
    world.agent.meter.record("chrome", 60)
    assert await world.agent.sync_once()
    assert world.usage_today() == {"chrome": 1}
    saved = " ".join(str(v) for (v,) in sqlite3.connect(tmp_path / "agent.db").execute("SELECT value FROM kv"))
    assert "ogka_" not in saved  # sổ tay không bao giờ giữ token truy cập


async def test_minutes_reach_the_parents_dashboard_and_are_never_counted_twice(world: World) -> None:
    world.agent.meter.record("chrome", 190)  # 3 phút 10 giây
    await world.agent.sync_once()
    assert world.usage_today() == {"chrome": 3}
    await world.agent.sync_once()  # không có gì mới
    assert world.usage_today() == {"chrome": 3}

    # Mất mạng đúng lúc nhận phản hồi: agent gửi lại CÙNG lô. Máy chủ phải nhận ra và không cộng lần hai.
    world.agent.meter.record("chrome", 60)
    world.agent.meter.flush()
    batch = world.store.outbox_batch(10)
    assert (await world.client.send_events(batch))["accepted"] == 1
    assert (await world.client.send_events(batch))["duplicates"] == 1
    assert world.usage_today() == {"chrome": 4}


async def test_a_new_app_shows_up_for_the_parent_to_sort_out(world: World) -> None:
    world.agent.meter.record("minecraft", 60)
    await world.agent.sync_once()
    apps = world.parent.get(f"/policy/{world.child_id}").json()["apps"]
    assert any(a["id"] == "minecraft" and a.get("isNew") for a in apps)


async def test_the_server_learns_a_games_fingerprint_and_a_renamed_copy_is_still_blocked(world: World, tmp_path: Path) -> None:
    """Đề F2.1 từ đầu đến cuối: agent gửi mã băm, máy chủ học; phụ huynh chặn trò chơi; trẻ đổi tên thành notepad.exe vẫn bị chặn."""
    game = tmp_path / "game.exe"
    game.write_bytes(b"MZ tro choi that" * 500)
    await world.agent.sync_once()
    world.agent.record_sample(Sample("game", 0, path=str(game)), 3)
    await world.agent.sync_once()
    policy = world.parent.get(f"/policy/{world.child_id}").json()
    entry = next(a for a in policy["apps"] if a["id"] == "game")
    assert entry["sha256"] == [world.agent.hasher.digest(str(game))]

    body = {k: v for k, v in policy.items() if k not in ("version", "bonusToday", "quotaToday")}
    body["apps"] = [a | {"rule": "block", "isNew": False} if a["id"] == "game" else a for a in body["apps"]]
    assert world.parent.put(f"/policy/{world.child_id}", json=body).status_code == 200
    await world.agent.sync_once()

    disguised = tmp_path / "notepad.exe"
    disguised.write_bytes(game.read_bytes())
    decision = world.agent.record_sample(Sample("notepad", 0, path=str(disguised)), 3)
    assert (decision.state, decision.scope) == ("block", "app")


async def test_blocks_on_the_childs_machine_show_up_as_a_count_for_both_sides(world: World) -> None:
    """Đề F3.2: dashboard có số lần bị chặn; Màn hình minh bạch của trẻ thấy đúng con số đó."""
    await world.agent.sync_once()
    devices = world.parent.get("/devices", params={"childId": world.child_id}).json()
    world.parent.post(f"/devices/{devices[0]['id']}/lock")
    await world.agent.sync_once()  # áp dụng lệnh khóa
    world.agent.record_sample(Sample("chrome", 301), 3)
    await world.agent.sync_once()  # gửi sự kiện "locked"
    report = world.parent.get(f"/reports/{world.child_id}").json()
    assert report["blockedToday"] == 1
    assert (await world.client.transparency())["blockedToday"] == 1


async def test_web_time_seen_by_the_dns_proxy_makes_the_top_10_sites_for_both_sides(world: World) -> None:
    """D6, đề F3.2: trẻ vào 12 trang, mỗi trang một quãng dài khác nhau; dashboard và màn hình của trẻ có đúng 10 trang lâu nhất."""
    from ogk_agent.dns_proxy import parse_query

    from .test_dns_proxy import build_query

    steady = [0.0]
    world.agent.steady = lambda: steady[0]
    await world.agent.sync_once()
    rule = world.agent.dns_filter()
    for k in range(1, 13):  # trang k được xem k phút, rồi trẻ rời máy đủ lâu để trang đó hết "đang mở"
        for tick in range(k * 20):
            if tick % 20 == 0:  # trang đang mở hỏi lại DNS (ảnh, video, hết hạn bộ đệm): ở đây mỗi phút một lần
                query = build_query(k, f"cdn{tick}.trang{k:02}.example")
                rule(parse_query(query), query)
            steady[0] += 3
            world.agent.record_sample(Sample("chrome", 0), 3)
        steady[0] += 600
    await world.agent.sync_once()

    expected = [{"domain": f"trang{k:02}.example", "minutes": k} for k in range(12, 2, -1)]
    assert world.parent.get(f"/reports/{world.child_id}").json()["topDomains"] == expected
    assert (await world.client.transparency())["topDomains"] == expected  # trẻ thấy đúng danh sách đó


async def test_parent_edits_reach_the_agent_through_the_bell(world: World) -> None:
    await world.agent.sync_once()
    wake, stop = asyncio.Event(), asyncio.Event()
    bell = asyncio.create_task(listen(world.base, world.client.access_token, wake, stop))
    try:
        await asyncio.sleep(0.5)  # chờ kênh chuông nối xong
        policy = world.parent.get(f"/policy/{world.child_id}").json()
        body = {k: policy[k] for k in ("quotaMode", "dailyQuota", "reminderMinutes", "schedules", "apps", "domainMode", "domains", "categoryRules", "allowDomains", "notifyNewApps")}
        body["quotaMode"], body["dailyQuota"] = "same", {d: 45 for d in body["dailyQuota"]}
        assert world.parent.put(f"/policy/{world.child_id}", json=body).status_code == 200

        await asyncio.wait_for(wake.wait(), timeout=5)  # chuông reo ngay, không phải chờ heartbeat 60 giây
        await world.agent.sync_once()
    finally:
        stop.set()
        await asyncio.wait_for(bell, timeout=5)
    assert world.store.policy()["dailyQuota"]["T5"] == 45
    commands = world.parent.get("/commands", params={"childId": world.child_id}).json()
    assert [c["state"] for c in commands if c["kind"] == "policy"] == ["applied"]


async def test_time_used_on_a_second_machine_counts_toward_the_same_quota(world: World, tmp_path: Path) -> None:
    """Trẻ có hai máy: quota là của trẻ. Máy thứ hai dùng 30 phút thì máy thứ nhất còn ít hơn đúng 30 phút."""
    await world.agent.sync_once()
    before = world.agent.decide(None).remaining_minutes
    pairing = world.parent.post(
        "/enroll/start", json={"childId": world.child_id, "deviceName": "Laptop của An", "os": "Windows 11", "parentAgrees": True}
    ).json()
    store2 = LocalStore(tmp_path / "agent2.db")
    client2 = ServerClient(world.base)
    try:
        assert await pair(client2, store2, pairing["code"], ask=lambda claim: True)
        await client2.aclose()
        client2 = ServerClient(world.base, store2.credentials().token)
        second = Agent(AgentConfig(data_dir=tmp_path / "may2", timezone=TZ), store2, client2, IdleSensor(), LogOnlyActions(), Clock(TZ))
        second.meter.record("chrome", 30 * 60)
        assert await second.sync_once() is True
        assert await world.agent.sync_once() is True
        assert world.agent.decide(None).remaining_minutes == before - 30
        assert second.decide(None).remaining_minutes == before - 30  # máy dùng giờ cũng thấy đúng con số đó
    finally:
        await client2.aclose()
        store2.close()


async def test_extra_time_from_the_parent_is_applied_on_both_sides(world: World) -> None:
    await world.agent.sync_once()
    assert world.parent.post(f"/policy/{world.child_id}/bonus", json={"minutes": 30}).status_code == 201
    await world.agent.sync_once()
    today = world.agent.clock.today().isoformat()
    assert world.store.bonus_for(today) == 30
    server_view = world.parent.get(f"/policy/{world.child_id}").json()
    assert server_view["bonusToday"] == 30
    assert world.agent.decide(None).remaining_minutes == server_view["quotaToday"]


async def test_a_parents_two_hour_pause_reaches_the_agent_and_both_sides_see_when_it_ends(world: World) -> None:
    """Đề F4 (điểm cộng): tạm nghỉ của phụ huynh 2 giờ, có ghi log, trẻ thấy."""
    await world.agent.sync_once()
    device_id = world.parent.get("/devices", params={"childId": world.child_id}).json()[0]["id"]
    assert world.parent.post(f"/devices/{device_id}/pause").status_code == 201
    await world.agent.sync_once()
    agent_end = world.agent.view()["pausedUntil"]
    server_end = world.parent.get("/devices", params={"childId": world.child_id}).json()[0]["pausedUntil"]
    assert agent_end and server_end
    assert abs((parse_iso(agent_end) - parse_iso(server_end)).total_seconds()) < 5  # cùng một mốc ở hai nơi
    assert world.agent.decide(None).cause == "pause"
    seen = [v["action"] for v in (await world.client.transparency())["parentViews"]]
    assert "Tạm nghỉ kiểm soát 2 giờ" in seen


async def test_deleting_all_data_beats_minutes_that_were_still_waiting_to_be_sent(world: World) -> None:
    await world.agent.sync_once()
    world.agent.meter.record("chrome", 300)  # 5 phút chưa kịp gửi
    assert world.parent.delete(f"/children/{world.child_id}/data").status_code == 200
    await world.agent.sync_once()
    assert world.usage_today() == {}  # không "sống lại" trên máy chủ
    assert world.agent.meter.used_minutes() == 0
    commands = world.parent.get("/commands", params={"childId": world.child_id}).json()
    assert [c["state"] for c in commands if c["kind"] == "delete-data"] == ["applied"]


async def test_after_the_parent_confirms_revoking_the_agent_stops_and_forgets(world: World) -> None:
    await world.agent.sync_once()
    world.agent.meter.record("chrome", 120)
    request = (await world.client._request("POST", "/requests", json={"kind": "revoke"})).json()  # trẻ gửi yêu cầu
    pending = world.parent.get("/requests", params={"childId": world.child_id}).json()["items"]
    assert [r["kind"] for r in pending] == ["revoke"]
    assert world.parent.post(f"/requests/{request['id']}/confirm-revoke").status_code == 200

    assert await world.agent.sync_once() is False
    assert world.store.state == "revoked"
    assert world.store.outbox_count() == 0 and world.agent.meter.used_minutes() == 0
    assert world.agent.record_sample(Sample("chrome", 0), 10) is None  # không đếm thêm
    with pytest.raises(Revoked):  # kể cả có cố gửi, máy chủ cũng từ chối
        await world.client.send_events([])
    # Vẫn đọc được trạng thái của chính mình để màn hình hiện "Đã thu hồi".
    mine = await world.client._request("GET", "/sync/device")
    assert mine.status_code == 200


async def test_child_uninstalling_stops_the_agent_at_its_next_sync(world: World) -> None:
    await world.agent.sync_once()
    await world.client.uninstall_self()
    assert await world.agent.sync_once() is False
    assert world.store.state == "revoked"


async def test_the_run_loop_ends_by_itself_when_consent_is_revoked(world: World) -> None:
    """Chạy cả vòng thật (lấy mẫu + đồng bộ + chuông): phụ huynh thu hồi thì agent tự dừng nhanh nhờ chuông."""
    config = AgentConfig(data_dir=world.agent.config.data_dir, timezone=TZ, heartbeat_seconds=30, sample_seconds=0.05)
    agent = Agent(config, world.store, world.client, IdleSensor(), LogOnlyActions(), world.agent.clock)
    stop = asyncio.Event()
    runner = asyncio.create_task(agent.run(stop))
    await asyncio.sleep(1.0)  # vòng chạy đầu tiên + kênh chuông đã nối
    request = (await world.client._request("POST", "/requests", json={"kind": "revoke"})).json()
    world.parent.post(f"/requests/{request['id']}/confirm-revoke")
    # Heartbeat đặt 30 giây, nên chỉ có chuông mới giúp agent dừng kịp trong vài giây.
    await asyncio.wait_for(runner, timeout=10)
    assert stop.is_set() and world.store.state == "revoked"


# ---- Tray UI nói chuyện với agent, agent nói chuyện với máy chủ -------------------------------------------------


async def test_the_child_asks_for_time_through_the_tray_port_and_the_parents_answer_comes_back(world: World, tmp_path: Path) -> None:
    await world.agent.sync_once()
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        tray = LocalClient(tmp_path)
        before = (await asyncio.to_thread(tray.status))["today"]["quotaMinutes"]
        asked = await asyncio.to_thread(tray.request_time, 30, "Làm bài tập")

        waiting = [r for r in world.parent.get("/requests", params={"childId": world.child_id}).json()["items"] if r["status"] == "pending"]
        assert [r["id"] for r in waiting] == [asked["id"]]
        assert world.parent.post(f"/requests/{asked['id']}/approve", json={"minutes": 30}).status_code == 200
        await world.agent.sync_once()  # lệnh cộng giờ tới agent

        today = (await asyncio.to_thread(tray.status))["today"]
        assert today["bonusMinutes"] == 30 and today["quotaMinutes"] == before + 30
        mine = await asyncio.to_thread(tray.my_requests)
        assert mine[0]["id"] == asked["id"] and mine[0]["status"] == "approved"
    finally:
        await api.stop()


async def test_a_mission_reported_done_on_the_tray_and_approved_by_the_parent_adds_time(world: World, tmp_path: Path) -> None:
    """Đề F1 (điểm cộng): phụ huynh giao nhiệm vụ, trẻ bấm "Xong rồi" trên Tray, phụ huynh duyệt thì agent cộng giờ."""
    await world.agent.sync_once()
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        tray = LocalClient(tmp_path)
        before = (await asyncio.to_thread(tray.status))["today"]["quotaMinutes"]
        given = world.parent.post(f"/children/{world.child_id}/missions", json={"title": "Dọn góc học tập", "minutes": 20}).json()
        [seen] = await asyncio.to_thread(tray.my_missions)
        assert seen["id"] == given["id"] and seen["status"] == "open"
        assert (await asyncio.to_thread(tray.mission_done, given["id"]))["status"] == "done"
        assert world.parent.post(f"/missions/{given['id']}/approve").status_code == 200
        await world.agent.sync_once()  # lệnh cộng giờ tới agent
        assert (await asyncio.to_thread(tray.status))["today"]["quotaMinutes"] == before + 20
        assert (await asyncio.to_thread(tray.my_missions))[0]["status"] == "approved"
    finally:
        await api.stop()


async def test_what_the_tray_shows_as_transparency_is_what_the_parent_sees_and_includes_the_parents_own_views(world: World, tmp_path: Path) -> None:
    await world.agent.sync_once()
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        report = world.parent.get(f"/reports/{world.child_id}").json()  # phụ huynh xem báo cáo: bị ghi vào nhật ký
        seen = await asyncio.to_thread(LocalClient(tmp_path).transparency)
        assert (seen["used"], seen["quota"], seen["last7"]) == (report["used"], report["quota"], report["last7"])
        assert any(view["action"] == "Xem báo cáo" for view in seen["parentViews"])  # trẻ thấy việc phụ huynh vừa xem (Quy định 4)
    finally:
        await api.stop()


async def test_the_child_asks_to_revoke_through_the_tray_port_and_the_parent_can_only_confirm(world: World, tmp_path: Path) -> None:
    await world.agent.sync_once()
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        tray = LocalClient(tmp_path)
        asked = await asyncio.to_thread(tray.request_revoke)
        assert world.parent.post(f"/requests/{asked['id']}/reject", json={}).status_code in (404, 405, 409, 422)  # không có đường từ chối
        assert world.parent.post(f"/requests/{asked['id']}/confirm-revoke").status_code == 200
        assert await world.agent.sync_once() is False
        status = await asyncio.to_thread(tray.status)
        assert status["state"] == "revoked" and "today" not in status  # Tray biết để báo "đã ngừng được quản lý"
    finally:
        await api.stop()


async def test_the_parent_uninstalls_on_the_childs_machine_with_their_password(world: World, tmp_path: Path) -> None:
    """Đề F4.5, trọn đường: Tray, cổng nội bộ, agent, máy chủ thật. Sai mật khẩu thì không có gì bị gỡ."""
    await world.agent.sync_once()
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        tray = LocalClient(tmp_path)
        with pytest.raises(AgentError) as wrong:
            await asyncio.to_thread(tray.uninstall_by_parent, "sai-mat-khau", None)
        assert wrong.value.detail == "Mật khẩu chưa đúng." and not wrong.value.stopped
        assert world.store.state == "active"

        await asyncio.to_thread(tray.uninstall_by_parent, "matkhau123", None)
        assert world.store.state == "unpaired"
        seen = world.parent.get("/sync/parent").json()
        assert seen["devices"][0]["status"] == "uninstalled"
        assert [e["actor"] for e in seen["audit"] if e["action"] == "Gỡ app bằng mật khẩu phụ huynh"] == ["parent"]
    finally:
        await api.stop()


async def test_with_two_step_on_the_tray_is_told_to_ask_for_the_code(world: World, tmp_path: Path) -> None:
    from ogk_server import totp

    secret = world.parent.post("/auth/totp/setup").json()["secret"]
    codes = world.parent.post("/auth/totp/enable", json={"code": totp.code_at(secret, totp.step_of(utcnow()))}).json()["backupCodes"]
    api = LocalApi(world.agent, tmp_path)
    await api.start()
    try:
        tray = LocalClient(tmp_path)
        with pytest.raises(AgentError) as asked:
            await asyncio.to_thread(tray.uninstall_by_parent, "matkhau123", None)
        assert asked.value.code == "totp_required" and "mã 6 số" in asked.value.detail
        await asyncio.to_thread(tray.uninstall_by_parent, "matkhau123", codes[0])
        assert world.store.state == "unpaired"
    finally:
        await api.stop()


async def test_turning_the_clock_back_3_hours_is_caught_logged_for_the_parent_and_shown_to_the_child(world: World) -> None:
    """F1.5 từ đầu đến cuối: trẻ lùi giờ máy 3 giờ. Agent giữ giờ thật, máy chủ ghi một dòng nhật ký, và trẻ thấy đúng dòng đó."""
    await world.agent.sync_once()
    world.agent.watch_clock()
    world.agent.clock._now_fn = lambda: utcnow() - timedelta(hours=3)  # giờ máy bị lùi (không đổi giờ thật của máy chạy test)
    world.agent.watch_clock()
    assert abs((world.agent.clock.now() - utcnow()).total_seconds()) < 5

    assert await world.agent.sync_once() is True  # gửi kèm heartbeat; đối chiếu giờ máy chủ thấy khớp, không ghi thêm
    logged = world.parent.get("/audit", params={"childId": world.child_id, "actor": "system"}).json()["items"]
    changes = [e for e in logged if e["action"] == "Giờ máy bị đổi"]
    assert len(changes) == 1 and changes[0]["detail"].startswith("Giờ máy bị chỉnh lùi 3 giờ")
    seen = (await world.client.transparency())["clockChanges"]
    assert [c["detail"] for c in seen] == [changes[0]["detail"]]
    assert abs((world.agent.clock.now() - utcnow()).total_seconds()) < 5


async def test_lock_now_from_the_parent_locks_the_running_agent_within_5_seconds(world: World) -> None:
    """Đề F4.2 và mục 4.3 gạch 3: lệnh khẩn tới máy trong 5 giây. Heartbeat đặt 30 giây, nên chỉ có chuông mới kịp."""
    config = AgentConfig(data_dir=world.agent.config.data_dir, timezone=TZ, heartbeat_seconds=30, sample_seconds=0.05)
    agent = Agent(config, world.store, world.client, IdleSensor(), LogOnlyActions(), world.agent.clock)
    stop = asyncio.Event()
    runner = asyncio.create_task(agent.run(stop))
    try:
        await asyncio.sleep(1.0)  # vòng chạy đầu tiên + kênh chuông đã nối
        assert agent.decide("chrome").state != "block"
        devices = world.parent.get("/devices", params={"childId": world.child_id}).json()
        started = time.monotonic()
        assert world.parent.post(f"/devices/{devices[0]['id']}/lock").status_code == 201
        while agent.decide("chrome").state != "block":
            assert time.monotonic() - started < 5, "máy chưa khóa sau 5 giây"
            await asyncio.sleep(0.05)
        elapsed = time.monotonic() - started
        print(f"Khóa ngay: agent khóa sau {elapsed:.3f} giây")

        await asyncio.sleep(0.5)  # chờ agent báo "đã áp dụng"
        assert world.parent.get("/devices", params={"childId": world.child_id}).json()[0]["parentLocked"] is True
        assert world.parent.post(f"/devices/{devices[0]['id']}/unlock").status_code == 201
        started = time.monotonic()
        while agent.decide("chrome").state == "block":
            assert time.monotonic() - started < 5, "máy chưa mở khóa sau 5 giây"
            await asyncio.sleep(0.05)
    finally:
        stop.set()
        await asyncio.wait_for(runner, timeout=10)
