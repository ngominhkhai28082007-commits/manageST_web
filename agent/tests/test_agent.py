"""Bộ não của agent: đếm giờ, đồng bộ với máy chủ, xử lý lệnh, và ngừng ghi ngay khi bị thu hồi."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from pathlib import Path

import pytest

from ogk_agent import integrity
from ogk_agent.agent import TAMPERED_REASON, Agent
from ogk_agent.api import Revoked, Unauthorized, Unreachable
from ogk_agent.clock import Clock, iso
from ogk_agent.config import AgentConfig
from ogk_agent.policy import Decision
from ogk_agent.sensors import UNKNOWN_APP, Sample
from ogk_agent.store import LocalStore

from .conftest import FakeNow

DAYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
TODAY = "2026-10-22"


def server_policy(version: int = 1, **overrides) -> dict:  # noqa: ANN003
    data = {
        "quotaMode": "same",
        "dailyQuota": {d: 120 for d in DAYS},
        "reminderMinutes": 10,
        "schedules": [],
        "apps": [],
        "domainMode": "blocklist",
        "domains": [],
        "notifyNewApps": True,
        "version": version,
        "bonusToday": 0,
        "quotaToday": 120,
    }
    return data | overrides


class FakeClient:
    """Máy chủ giả: ghi lại mọi lệnh gọi theo thứ tự để test kiểm tra được cả thứ tự."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.commands: list[dict] = []
        self.policy = server_policy()
        self.heartbeat_error: Exception | None = None
        self.events_error: Exception | None = None
        self.ack_errors: dict[tuple[str, str], Exception] = {}
        self.received: list[dict] = []
        self.clock_changes: list[dict] = []
        self.app_hashes: list[dict] = []
        #: Giờ máy chủ trả ở heartbeat. Rỗng: agent không đối chiếu.
        self.server_time = ""
        #: Khóa ký chính sách của máy này (đề F4.3); `signs = False` giả một bản chính sách bị sửa trên đường truyền.
        self.key = b"khoa-thu-32-byte-khoa-thu-32-byt"
        self.signs = True
        #: Số giây các máy khác của cùng trẻ đã dùng hôm nay, máy chủ gửi kèm heartbeat.
        self.others_today: dict[str, int] = {}

    async def heartbeat(self, policy_version: int, app_version: str, clock_changes: list[dict] | None = None, app_hashes: list[dict] | None = None) -> dict:
        self.calls.append(("heartbeat", policy_version))
        if self.heartbeat_error:
            raise self.heartbeat_error
        self.clock_changes.extend(clock_changes or [])
        self.app_hashes.extend(app_hashes or [])
        commands, self.commands = self.commands, []
        latest = self.policy["version"]
        return {"serverTime": self.server_time, "latestPolicyVersion": latest, "policyStale": policy_version != latest, "commands": commands,
                "othersToday": dict(self.others_today)}

    async def access_token(self) -> str:
        return "ogka_fake"

    async def fetch_policy_key(self) -> bytes:
        self.calls.append(("key",))
        return self.key

    async def fetch_policy(self, have_version: int) -> dict | None:
        self.calls.append(("policy", have_version))
        if have_version == self.policy["version"]:
            return None
        signature = integrity.sign(self.key, self.policy) if self.signs else "chu-ky-sai"
        return dict(self.policy) | {"signature": signature}

    async def send_events(self, events: list[dict]) -> dict:
        self.calls.append(("events", [f"{e['subject']}:{e['durationSec'] // 60}" for e in events]))
        if self.events_error:
            raise self.events_error
        self.received.extend(events)
        return {"accepted": len(events), "duplicates": 0, "rejected": 0}

    async def ack(self, command_id: str, state: str) -> dict:
        self.calls.append(("ack", command_id, state))
        if (command_id, state) in self.ack_errors:
            raise self.ack_errors[(command_id, state)]
        return {}

    def kinds(self) -> list[str]:
        return [c[0] for c in self.calls]


class FakeSensor:
    def sample(self) -> Sample:
        return Sample("chrome", 0)


class RecordingActions:
    def __init__(self) -> None:
        self.decisions: list[tuple[Decision, str | None]] = []
        self.disguised: list[bool] = []
        self.released = False

    def apply(self, decision: Decision, app: str | None, *, disguised: bool = False) -> None:
        self.decisions.append((decision, app))
        self.disguised.append(disguised)

    def release(self) -> None:
        self.released = True


@pytest.fixture
def client() -> FakeClient:
    return FakeClient()


@pytest.fixture
def actions() -> RecordingActions:
    return RecordingActions()


@pytest.fixture
def agent(store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, actions: RecordingActions, tmp_path: Path) -> Agent:
    store.save_credentials("http://server", "dev1", "ogk_tok")
    agent = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), actions, clock)
    agent.steady = lambda: now.steady
    return agent


def command(cid: str, kind: str, payload: dict | None = None, state: str = "sent") -> dict:
    return {"id": cid, "deviceId": "dev1", "kind": kind, "state": state, "createdAt": "", "appliedAt": None, "requestId": None, "payload": payload or {}}


# ---- đếm giờ ---------------------------------------------------------------------------------------


def test_active_time_is_counted_per_app(agent: Agent) -> None:
    agent.record_sample(Sample("chrome", 2), 3)
    agent.record_sample(Sample("game", 0), 3)
    assert agent.meter.used_by_app_minutes() == {"chrome": 3 / 60, "game": 3 / 60}


def test_idle_time_is_not_counted(agent: Agent) -> None:
    agent.record_sample(Sample("chrome", 301), 10)  # quá 5 phút không đụng chuột hay phím
    assert agent.meter.used_minutes() == 0


def test_each_new_block_of_an_app_is_recorded_once_for_the_tray_to_explain(agent: Agent, store: LocalStore) -> None:
    store.save_policy(1, server_policy(apps=[{"id": "game", "name": "Trò chơi A", "group": "Trò chơi", "rule": "block"}]))
    agent.record_sample(Sample("game", 0), 3)
    agent.record_sample(Sample("game", 0), 3)  # vẫn đang mở: cùng một lần chặn
    assert agent.view()["blockedApp"] == {"seq": 1, "app": "game", "name": "Trò chơi A", "reason": "Bố mẹ đã chặn ứng dụng này."}
    agent.record_sample(Sample("chrome", 0), 3)
    agent.record_sample(Sample("game", 0), 3)  # mở lại: lần chặn mới
    assert agent.view()["blockedApp"]["seq"] == 2


def test_a_locked_screen_is_not_counted_even_right_after_locking(agent: Agent) -> None:
    """Đề F1.3: bấm Win+L là ngừng tính ngay, không chờ đủ 5 phút rảnh tay."""
    agent.record_sample(Sample("chrome", 0), 3)
    agent.record_sample(Sample("lockapp", 1, locked=True), 3)
    agent.record_sample(Sample(None, 2, locked=True), 3)
    assert agent.meter.used_by_app_minutes() == {"chrome": 3 / 60}
    assert agent.last_app is None  # Tray không hiện "đang mở lockapp"


def test_unknown_foreground_still_counts_as_screen_time(agent: Agent) -> None:
    agent.record_sample(Sample(None, 0), 10)
    assert UNKNOWN_APP in agent.meter.used_by_app_minutes()


def test_a_long_gap_between_samples_is_capped(agent: Agent) -> None:
    """Máy ngủ đông hay treo vài giờ không được tính thành vài giờ dùng máy."""
    agent.record_sample(Sample("chrome", 0), 7200)
    assert agent.meter.used_minutes() <= 0.5


def test_every_sample_is_judged_against_the_policy(agent: Agent, actions: RecordingActions, store: LocalStore) -> None:
    store.save_policy(1, {k: v for k, v in server_policy().items() if k not in {"version", "bonusToday", "quotaToday"}})
    agent.record_sample(Sample("chrome", 0), 10)
    [(decision, app)] = actions.decisions
    assert decision.state == "allow" and app == "chrome"


def test_without_a_policy_everything_is_allowed(agent: Agent, actions: RecordingActions) -> None:
    agent.record_sample(Sample("chrome", 0), 10)
    assert actions.decisions[0][0].state == "allow"


# ---- đồng bộ: chính sách ---------------------------------------------------------------------------


async def test_first_sync_downloads_the_policy(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    assert await agent.sync_once() is True
    assert client.kinds() == ["heartbeat", "key", "policy"]  # lần đầu: lấy khóa kiểm chữ ký rồi mới tải chính sách
    assert store.policy_version() == 1
    assert store.policy()["dailyQuota"]["T5"] == 120
    assert "signature" not in store.policy() and store.policy_signature()  # giữ đúng bản đã ký, chữ ký để riêng


async def test_unchanged_policy_is_not_downloaded_again(agent: Agent, client: FakeClient) -> None:
    await agent.sync_once()
    client.calls.clear()
    await agent.sync_once()
    assert client.kinds() == ["heartbeat"]


async def test_new_policy_version_is_downloaded(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    await agent.sync_once()
    client.policy = server_policy(2, dailyQuota={d: 60 for d in DAYS})
    await agent.sync_once()
    assert store.policy_version() == 2
    assert store.policy()["dailyQuota"]["T5"] == 60


async def test_bonus_reported_by_the_server_is_adopted(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    client.policy = server_policy(bonusToday=25)
    await agent.sync_once()
    assert store.bonus_for(TODAY) == 25


async def test_time_used_on_the_childs_other_machines_counts_toward_the_quota(agent: Agent, client: FakeClient) -> None:
    """Quota là của trẻ chứ không phải của từng máy: 100 phút dùng ở máy khác thì máy này chỉ còn 20 phút."""
    client.others_today = {"chrome": 100 * 60}
    await agent.sync_once()
    decision = agent.record_sample(Sample("chrome", 0), 60)
    assert decision.remaining_minutes == 20  # quyết định trước, rồi mới cộng phút vừa dùng
    assert agent.view()["today"]["usedMinutes"] >= 100  # trẻ thấy cả giờ ở máy khác, đúng con số phụ huynh thấy


async def test_the_quota_runs_out_when_the_other_machines_used_it_all(agent: Agent, client: FakeClient) -> None:
    client.others_today = {"chrome": 125 * 60}  # đã qua cả 60 giây ân hạn
    await agent.sync_once()
    assert agent.record_sample(Sample("chrome", 0), 3).state == "block"


async def test_the_server_figure_for_other_machines_replaces_the_old_one(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    client.others_today = {"chrome": 600, "game": 300}
    await agent.sync_once()
    client.others_today = {"chrome": 900}
    await agent.sync_once()
    assert store.usage_elsewhere(TODAY) == {"chrome": 900}


# ---- chữ ký chính sách (F4.3) ------------------------------------------------------------------------


async def test_a_policy_with_a_bad_signature_is_refused_and_the_old_one_kept(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    await agent.sync_once()
    client.policy = server_policy(2, dailyQuota={d: 600 for d in DAYS})
    client.signs = False  # bị sửa trên đường truyền
    await agent.sync_once()
    assert store.policy_version() == 1 and store.policy()["dailyQuota"]["T5"] == 120


async def test_editing_the_policy_in_the_local_notebook_locks_until_the_real_one_is_back(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    """Trẻ sửa tay agent.db để tăng quota: agent không dùng bản đó, cũng không coi như "chưa có chính sách" (cho dùng thoải mái)."""
    await agent.sync_once()
    forged = store.policy() | {"dailyQuota": {d: 1440 for d in DAYS}}
    store.save_policy(1, forged, store.policy_signature())  # giữ nguyên chữ ký cũ
    decision = agent.record_sample(Sample("chrome", 0), 3)
    assert (decision.state, decision.reason) == ("block", TAMPERED_REASON)
    assert agent.view()["today"]["quotaMinutes"] is None  # không đem số đã bị sửa ra hiện cho trẻ

    await agent.sync_once()  # tải lại bản đúng từ máy chủ
    assert store.policy()["dailyQuota"]["T5"] == 120
    assert agent.record_sample(Sample("chrome", 0), 3).state == "allow"


async def test_a_device_paired_before_signing_existed_gets_its_key_and_a_signed_copy(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    store.save_policy(1, {k: v for k, v in server_policy().items() if k not in {"version", "bonusToday", "quotaToday"}})  # bản cũ, không chữ ký
    await agent.sync_once()
    assert store.policy_key() == client.key and integrity.verify(client.key, store.policy(), store.policy_signature())


async def test_a_new_server_secret_is_picked_up_instead_of_refusing_every_policy(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    await agent.sync_once()
    client.key = b"khoa-moi-sau-khi-doi-bi-mat-0000"
    client.policy = server_policy(2, dailyQuota={d: 90 for d in DAYS})
    await agent.sync_once()
    assert store.policy_version() == 2 and store.policy_key() == client.key


# ---- đồng bộ: lệnh ---------------------------------------------------------------------------------


async def test_grant_time_is_acknowledged_step_by_step_and_extends_today(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    client.commands = [command("c1", "grant-time", {"minutes": 30})]
    await agent.sync_once()
    acks = [c for c in client.calls if c[0] == "ack"]
    assert acks == [("ack", "c1", "received"), ("ack", "c1", "applied")]
    assert store.bonus_for(TODAY) == 30


async def test_lock_now_locks_the_device_at_once_and_unlock_lifts_only_the_parents_lock(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    """Đề F4.2 và mục 4.3: lệnh khẩn có hiệu lực ngay ở lần đồng bộ (chuông rung là đồng bộ), không có 60 giây ân hạn."""
    await agent.sync_once()
    client.commands = [command("c1", "lock-now")]
    await agent.sync_once()
    assert ("ack", "c1", "applied") in client.calls
    decision = agent.record_sample(Sample("chrome", 0), 3)
    assert (decision.state, decision.scope) == ("block", "device")
    assert decision.reason.startswith("Bố mẹ đã khóa máy")
    assert agent.view()["decision"]["reason"] == decision.reason  # Tray nói cho trẻ đúng lý do

    client.commands = [command("c2", "unlock")]
    await agent.sync_once()
    assert agent.record_sample(Sample("chrome", 0), 3).state == "allow"
    store.add_usage(TODAY, "chrome", 125 * 60)
    assert agent.decide("chrome").state == "block"  # mở khóa không xóa giới hạn hết giờ


async def test_a_parents_pause_lifts_the_time_limits_for_two_hours_and_resume_ends_it(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    """Đề F4 (điểm cộng): "tạm nghỉ của phụ huynh" 2 giờ. Hết giờ thì khóa lại như cũ; trẻ thấy lúc hết trên Tray."""
    await agent.sync_once()
    store.add_usage(TODAY, "chrome", 125 * 60)
    assert agent.decide("chrome").state == "block"

    client.commands = [command("c1", "pause", {"minutes": 120})]
    await agent.sync_once()
    assert ("ack", "c1", "applied") in client.calls
    assert agent.decide("chrome").state == "allow"
    assert agent.view()["pausedUntil"] == iso(now.now + timedelta(minutes=120))

    client.commands = [command("c2", "resume")]
    await agent.sync_once()
    assert agent.decide("chrome").state == "block" and agent.view()["pausedUntil"] is None

    client.commands = [command("c3", "pause", {"minutes": 120})]
    await agent.sync_once()
    now.advance(minutes=121)
    assert agent.decide("chrome").state == "block" and agent.view()["pausedUntil"] is None  # tự hết sau 2 giờ


async def test_the_parents_lock_survives_a_restart_and_works_before_any_policy_arrives(store: LocalStore, client: FakeClient, clock: Clock, actions: RecordingActions, tmp_path: Path) -> None:
    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.set_parent_lock(True)
    fresh = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), actions, clock)
    assert store.policy() is None
    assert fresh.decide("chrome").state == "block"
    store.set_parent_lock(False)
    assert fresh.decide("chrome").state == "allow"


async def test_command_the_agent_already_received_is_only_acked_as_applied(agent: Agent, client: FakeClient) -> None:
    client.commands = [command("c1", "grant-time", {"minutes": 5}, state="received")]
    await agent.sync_once()
    assert [c for c in client.calls if c[0] == "ack"] == [("ack", "c1", "applied")]


async def test_a_command_is_never_applied_twice(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    """Agent sập sau khi áp dụng nhưng trước khi báo "đã áp dụng": lần sau lệnh quay lại, không được cộng giờ lần nữa."""
    client.ack_errors[("c1", "applied")] = Unreachable("mất mạng")
    client.commands = [command("c1", "grant-time", {"minutes": 30})]
    await agent.sync_once()
    client.ack_errors.clear()
    client.commands = [command("c1", "grant-time", {"minutes": 30}, state="received")]
    await agent.sync_once()
    assert store.bonus_for(TODAY) == 30


async def test_cancelled_command_is_skipped(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    from ogk_agent.api import ApiError

    client.ack_errors[("c1", "received")] = ApiError(409, "Lệnh đã bị hủy")
    client.commands = [command("c1", "grant-time", {"minutes": 30})]
    await agent.sync_once()
    assert store.bonus_for(TODAY) == 0


async def test_open_app_allows_that_app_for_the_granted_minutes(agent: Agent, client: FakeClient, store: LocalStore, clock: Clock, now: FakeNow) -> None:
    client.commands = [command("c1", "open-app", {"appId": "game", "minutes": 20})]
    await agent.sync_once()
    assert store.allowed_apps(clock.now()) == {"game"}
    now.advance(minutes=21)
    assert store.allowed_apps(clock.now()) == set()


async def test_policy_command_triggers_a_fresh_download(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    await agent.sync_once()
    client.policy = server_policy(2, reminderMinutes=5)
    client.calls.clear()
    client.commands = [command("c1", "policy", {"version": 2})]
    await agent.sync_once()
    assert store.policy()["reminderMinutes"] == 5


async def test_unknown_command_is_reported_as_failed(agent: Agent, client: FakeClient) -> None:
    client.commands = [command("c1", "format-disk")]
    await agent.sync_once()
    assert ("ack", "c1", "failed") in client.calls
    assert ("ack", "c1", "applied") not in client.calls


async def test_delete_data_wipes_local_data_before_anything_is_uploaded(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    """Nếu xóa sau khi gửi thì dữ liệu cũ "sống lại" trên máy chủ ngay sau khi phụ huynh xóa."""
    agent.meter.record("chrome", 600)  # 10 phút chờ gửi
    store.add_bonus(TODAY, 15)
    client.commands = [command("c1", "delete-data")]
    await agent.sync_once()
    assert client.received == []
    assert "events" not in client.kinds()
    assert store.usage_seconds(TODAY) == {}
    assert store.bonus_for(TODAY) == 0
    assert store.policy_version() == 1  # chính sách không bị xóa


# ---- đồng bộ: gửi sự kiện ---------------------------------------------------------------------------


async def test_whole_minutes_are_uploaded_and_removed_from_the_queue(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    agent.meter.record("chrome", 150)
    await agent.sync_once()
    assert client.received[0]["subject"] == "chrome" and client.received[0]["durationSec"] == 120
    assert store.outbox_count() == 0


async def test_failed_upload_keeps_the_events_and_resends_the_same_ids(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    agent.meter.record("chrome", 120)
    client.events_error = Unreachable("mất mạng giữa chừng")
    assert await agent.sync_once() is False
    first_id = store.outbox_batch(10)[0]["clientEventId"]
    client.events_error = None
    await agent.sync_once()
    assert client.received[0]["clientEventId"] == first_id  # cùng mã: máy chủ sẽ nhận ra nếu đã nhận lần trước
    assert store.outbox_count() == 0


async def test_offline_agent_keeps_counting_and_catches_up_later(agent: Agent, client: FakeClient) -> None:
    client.heartbeat_error = Unreachable("mất mạng")
    agent.meter.record("chrome", 120)
    assert await agent.sync_once() is False
    agent.record_sample(Sample("chrome", 0), 3)  # vẫn đếm khi mất mạng
    agent.meter.record("chrome", 117)
    client.heartbeat_error = None
    await agent.sync_once()
    minutes = [e for e in client.received if e["type"] == "app_stop"]
    assert [e["durationSec"] for e in minutes] == [240]


# ---- bị thu hồi / mất quyền -------------------------------------------------------------------------


async def test_revoked_device_stops_recording_immediately(agent: Agent, client: FakeClient, store: LocalStore, actions: RecordingActions) -> None:
    agent.meter.record("chrome", 120)
    client.heartbeat_error = Revoked(403, "đã thu hồi")
    await agent.sync_once()
    assert store.state == "revoked"
    assert actions.released  # gỡ mọi chặn: không được chặn nhầm một máy đã thu hồi
    assert store.usage_seconds(TODAY) == {}  # dữ liệu đã thu thập bị bỏ khỏi máy
    assert store.outbox_count() == 0
    client.calls.clear()
    agent.record_sample(Sample("chrome", 0), 10)
    assert agent.meter.used_minutes() == 0  # không đếm thêm
    assert await agent.sync_once() is False
    assert client.calls == []  # và không nói chuyện với máy chủ nữa


async def test_revoked_during_upload_is_also_final(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    agent.meter.record("chrome", 120)
    client.events_error = Revoked(403, "đã thu hồi")
    await agent.sync_once()
    assert store.state == "revoked"
    assert store.outbox_count() == 0


async def test_invalid_token_unpairs_the_device(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    client.heartbeat_error = Unauthorized(401, "Token thiết bị không hợp lệ.")
    await agent.sync_once()
    assert store.state == "unpaired"
    assert store.credentials() is None


async def test_sync_does_nothing_when_not_paired(store: LocalStore, client: FakeClient, clock: Clock, actions: RecordingActions, tmp_path: Path) -> None:
    agent = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), actions, clock)
    assert await agent.sync_once() is False
    assert client.calls == []


# ---- chống chỉnh đồng hồ (F1.5) ---------------------------------------------------------------------

BEDTIME = {"id": "s1", "kind": "lock", "name": "Giờ ngủ", "days": list(DAYS), "from": "21:00", "to": "07:00"}


def _sample_after(agent: Agent, now: FakeNow, seconds: float = 10) -> Decision | None:
    now.advance(seconds=seconds)
    agent.watch_clock()
    return agent.record_sample(Sample("chrome", 0), seconds)


async def test_turning_the_clock_back_3_hours_gives_no_extra_time_and_is_recorded(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    """Tiêu chí F1.5: lùi đồng hồ 3 giờ thì quota không tăng, và có sự kiện được ghi nhận."""
    await agent.sync_once()  # tải chính sách: 120 phút mỗi ngày
    now.advance(hours=1)  # 21:30
    store.add_usage(TODAY, "chrome", 121 * 60)  # đã dùng hết, cả 60 giây ân hạn
    agent.watch_clock()
    before = agent.view()["today"]
    assert before["remainingMinutes"] == 0

    now.set_system_clock(hours=-3)  # 18:30 trên máy
    decision = _sample_after(agent, now)

    assert decision.state == "block"
    assert agent.view()["today"]["remainingMinutes"] == 0
    assert agent.clock.local().hour == 21  # giờ thật vẫn là 21:30, không phải 18:30
    [(_, change)] = store.clock_changes(10)
    assert change["source"] == "jump" and change["shiftSeconds"] == -3 * 3600

    await agent.sync_once()
    assert client.clock_changes == [change]  # gửi lên máy chủ kèm heartbeat
    assert store.clock_changes(10) == []


async def test_turning_the_clock_back_out_of_bedtime_keeps_the_device_locked(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    client.policy = server_policy(schedules=[BEDTIME])
    await agent.sync_once()
    now.advance(hours=2)  # 22:30, đang giờ ngủ
    agent.watch_clock()
    now.set_system_clock(hours=-3)  # 19:30 trên máy: ngoài giờ ngủ
    decision = _sample_after(agent, now)
    assert decision.state == "block" and decision.reason.startswith("Giờ ngủ")


async def test_pushing_the_clock_past_midnight_does_not_start_a_new_day(agent: Agent, store: LocalStore, client: FakeClient, now: FakeNow) -> None:
    await agent.sync_once()
    store.add_usage(TODAY, "chrome", 120 * 60)
    agent.watch_clock()
    now.set_system_clock(hours=12)  # sáng hôm sau trên máy
    decision = _sample_after(agent, now)
    assert agent.clock.today().isoformat() == TODAY
    assert decision.remaining_minutes == 0
    assert store.clock_changes(10)[0][1]["shiftSeconds"] == 12 * 3600


async def test_a_clock_change_waits_offline_and_is_sent_once_the_server_answers(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    agent.watch_clock()
    now.set_system_clock(hours=-3)
    _sample_after(agent, now)
    client.heartbeat_error = Unreachable("mất mạng")
    await agent.sync_once()
    assert len(store.clock_changes(10)) == 1  # chưa gửi được thì vẫn giữ
    client.heartbeat_error = None
    await agent.sync_once()
    assert len(client.clock_changes) == 1 and store.clock_changes(10) == []


def test_normal_time_passing_and_tiny_jitter_are_not_clock_changes(agent: Agent, store: LocalStore, now: FakeNow) -> None:
    agent.watch_clock()
    for _ in range(30):
        _sample_after(agent, now)
    now.set_system_clock(seconds=3)  # dưới ngưỡng 5 giây (ví dụ Windows tự chỉnh giờ một chút)
    _sample_after(agent, now)
    assert store.clock_changes(10) == []


async def test_server_time_catches_a_clock_changed_while_the_agent_was_off(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    real = now.now
    now.set_system_clock(hours=-3)  # trẻ lùi giờ lúc agent tắt: agent mới bật không thấy cú nhảy nào
    client.server_time = iso(real)
    await agent.sync_once()
    assert agent.clock.now() == real
    [(_, change)] = store.clock_changes(10)
    assert change["source"] == "server" and change["shiftSeconds"] == -3 * 3600


async def test_small_drift_against_the_server_is_corrected_silently(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    client.server_time = iso(now.now + timedelta(seconds=20))
    await agent.sync_once()
    assert agent.clock.offset == timedelta(seconds=20)
    assert store.clock_changes(10) == []


async def test_a_heartbeat_right_after_a_clock_change_does_not_correct_twice(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    """Heartbeat chạy giữa lúc đổi giờ và lần lấy mẫu kế tiếp: chỉnh một lần thôi, ghi một sự kiện."""
    agent.watch_clock()
    now.set_system_clock(hours=-3)
    client.server_time = iso(now.now + timedelta(hours=3))
    await agent.sync_once()
    _sample_after(agent, now)
    assert agent.clock.now() == now.now + timedelta(hours=3)
    assert len(store.clock_changes(10)) == 1


def test_the_correction_survives_a_restart(agent: Agent, store: LocalStore, client: FakeClient, now: FakeNow, actions: RecordingActions, tmp_path: Path) -> None:
    agent.watch_clock()
    now.set_system_clock(hours=-3)
    _sample_after(agent, now)
    restarted = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), actions, Clock("Asia/Ho_Chi_Minh", now_fn=lambda: now.now))
    assert restarted.clock.local().hour == 20  # 20:30 + 10 giây, không phải 17:30


async def test_a_revoked_device_does_not_watch_the_clock(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    client.heartbeat_error = Revoked(403, "đã thu hồi")
    await agent.sync_once()
    agent.watch_clock()
    now.set_system_clock(hours=-3)
    _sample_after(agent, now)
    assert store.clock_changes(10) == []


# ---- chính sách hết hạn khi mất liên lạc lâu (mục 4.3, P5: 7 ngày rồi chỉ nhắc) ------------------------------


async def _offline_after_using_up_today(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    await agent.sync_once()  # lần cuối nói chuyện được với máy chủ
    client.heartbeat_error = Unreachable("máy chủ hỏng")
    store.add_usage(TODAY, "chrome", 121 * 60)


async def test_the_last_policy_is_still_enforced_for_7_days_without_the_server(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    await _offline_after_using_up_today(agent, client, store)
    now.advance(days=6, hours=23)
    store.add_usage(agent.clock.today().isoformat(), "chrome", 121 * 60)
    await agent.sync_once()
    assert agent.decide("chrome").state == "block"
    assert agent.view()["policyExpired"] is False


async def test_after_7_days_without_the_server_blocks_become_reminders_and_the_child_is_told(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    await _offline_after_using_up_today(agent, client, store)
    now.advance(days=7, minutes=1)
    store.add_usage(agent.clock.today().isoformat(), "chrome", 121 * 60)  # hôm nay cũng đã dùng hết
    decision = agent.decide("chrome")
    assert decision.state == "remind"
    assert decision.reason.startswith("Bạn đã dùng hết giờ hôm nay.") and "chỉ nhắc, không khóa" in decision.reason
    assert agent.view()["policyExpired"] is True
    store.wipe_collected()
    assert "chỉ nhắc" in agent.decide("chrome").reason  # còn giờ cũng vẫn báo: trẻ biết luật đang tạm nới

    client.heartbeat_error = None  # có mạng lại
    await agent.sync_once()
    store.add_usage(agent.clock.today().isoformat(), "chrome", 121 * 60)
    assert agent.decide("chrome").state == "block"


async def test_the_parents_lock_and_a_tampered_policy_still_lock_after_7_days(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    await _offline_after_using_up_today(agent, client, store)
    now.advance(days=8)
    store.set_parent_lock(True)
    assert agent.decide("chrome").state == "block"
    store.set_parent_lock(False)
    store.save_policy(1, store.policy() | {"dailyQuota": {d: 1440 for d in DAYS}}, store.policy_signature())
    assert agent.decide("chrome").reason == TAMPERED_REASON


async def test_moving_the_clock_8_days_ahead_does_not_expire_the_policy(agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow) -> None:
    await _offline_after_using_up_today(agent, client, store)
    agent.watch_clock()
    now.set_system_clock(days=8)  # trẻ đẩy đồng hồ tới 8 ngày
    now.advance(seconds=3)
    agent.watch_clock()
    assert agent.decide("chrome").state == "block"


def test_the_last_contact_survives_a_restart(store: LocalStore, clock: Clock, now: FakeNow, client: FakeClient, actions: RecordingActions, tmp_path: Path) -> None:
    store.save_credentials("http://server", "dev1", "ogk_tok")
    store.save_last_contact(now.now)
    now.advance(days=8)
    restarted = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), actions, clock)
    assert restarted.policy_expired() is True


# ---- biểu tượng khay phải chạy thì agent mới chạy (F5.9) --------------------------------------------------


class CountingSensor:
    def __init__(self) -> None:
        self.samples = 0

    def sample(self) -> Sample:
        self.samples += 1
        return Sample("chrome", 0)


def test_without_the_tray_for_60_seconds_the_agent_pauses_and_lets_go_of_every_block(agent: Agent, actions: RecordingActions, now: FakeNow) -> None:
    assert agent.tray_ok() is True  # mới khởi động: chờ Tray bật lên
    now.advance(seconds=59)
    assert agent.tray_ok() is True
    now.advance(seconds=2)
    assert agent.tray_ok() is False and agent.paused
    assert actions.released  # không được để máy bị khóa trong khi trẻ không thấy biểu tượng nào giải thích

    agent.note_tray()  # Tray chạy lại
    assert agent.tray_ok() is True and not agent.paused
    now.advance(seconds=61)
    assert agent.tray_ok() is False  # Tray tắt lần nữa


async def test_while_paused_the_run_loop_neither_samples_nor_talks_to_the_server(
    store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, actions: RecordingActions, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store.save_credentials("http://server", "dev1", "ogk_tok")
    sensor = CountingSensor()
    config = AgentConfig(data_dir=tmp_path, heartbeat_seconds=0.05, sample_seconds=0.02)
    agent = Agent(config, store, client, sensor, actions, clock)
    agent.steady = lambda: now.steady
    stop = asyncio.Event()

    async def no_chime(*_args, **_kwargs) -> None:  # noqa: ANN002, ANN003 - không có máy chủ WebSocket trong test này
        await stop.wait()

    monkeypatch.setattr("ogk_agent.agent.listen", no_chime)
    try:
        runner = asyncio.create_task(agent.run(stop))
        await asyncio.sleep(0.2)
        assert sensor.samples > 0 and client.kinds().count("heartbeat") > 0  # có Tray (vừa khởi động): chạy bình thường

        now.steady += 61  # 61 giây không thấy Tray
        await asyncio.sleep(0.1)
        samples, calls = sensor.samples, len(client.calls)
        await asyncio.sleep(0.3)
        assert agent.paused and sensor.samples == samples and len(client.calls) == calls

        agent.note_tray()
        await asyncio.sleep(0.3)
        assert not agent.paused and sensor.samples > samples
        assert agent.meter.used_minutes() < 1  # 61 giây tạm dừng không bị tính bù
    finally:
        stop.set()
        await asyncio.wait_for(runner, timeout=5)


# ---- nhận ứng dụng bằng SHA-256 của tệp chương trình (F2.1) -------------------------------------------------


def _exe(tmp_path: Path, name: str, content: bytes) -> str:
    path = tmp_path / name
    path.write_bytes(content)
    return str(path)


async def test_renaming_a_blocked_game_to_notepad_does_not_get_past_the_block(agent: Agent, client: FakeClient, store: LocalStore, actions: RecordingActions, tmp_path: Path) -> None:
    """Tiêu chí F2.1: đổi tên tệp vẫn nhận đúng ứng dụng."""
    game = _exe(tmp_path, "game.exe", b"MZ tro choi A")
    game_hash = agent.hasher.digest(game)
    client.policy = server_policy(apps=[
        {"id": "game", "name": "Trò chơi A", "group": "Trò chơi", "rule": "block", "sha256": [game_hash]},
        {"id": "notepad", "name": "Notepad", "group": "Công cụ", "rule": "allow"},
    ])
    await agent.sync_once()
    disguised = _exe(tmp_path, "notepad.exe", b"MZ tro choi A")  # chép trò chơi, đổi tên thành notepad.exe
    decision = agent.record_sample(Sample("notepad", 0, path=disguised), 3)
    assert (decision.state, decision.scope) == ("block", "app")
    assert agent.meter.used_by_app_minutes() == {"game": 3 / 60}  # giờ dùng tính cho trò chơi, không phải notepad
    assert actions.decisions[-1][1] == "notepad" and actions.disguised[-1] is True  # đóng tiến trình theo tên tệp thật
    assert agent.view()["blockedApp"]["name"] == "Trò chơi A"


async def test_the_real_notepad_stays_allowed(agent: Agent, client: FakeClient, store: LocalStore, tmp_path: Path) -> None:
    client.policy = server_policy(apps=[{"id": "game", "name": "Trò chơi A", "group": "Trò chơi", "rule": "block", "sha256": ["0" * 64]}])
    await agent.sync_once()
    notepad = _exe(tmp_path, "notepad.exe", b"MZ notepad that")
    assert agent.record_sample(Sample("notepad", 0, path=notepad), 3).state == "allow"


async def test_a_new_fingerprint_is_sent_once_with_the_heartbeat(agent: Agent, client: FakeClient, store: LocalStore, tmp_path: Path) -> None:
    await agent.sync_once()
    exe = _exe(tmp_path, "minecraft.exe", b"MZ minecraft")
    agent.record_sample(Sample("minecraft", 0, path=exe), 3)
    agent.record_sample(Sample("minecraft", 0, path=exe), 3)
    await agent.sync_once()
    assert client.app_hashes == [{"app": "minecraft", "sha256": agent.hasher.digest(exe)}]
    await agent.sync_once()
    assert len(client.app_hashes) == 1  # đã gửi thì không gửi lại


# ---- số lần bị chặn (F3.2) -------------------------------------------------------------------------------------


async def test_each_block_is_sent_once_and_carries_no_minutes(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    client.policy = server_policy(apps=[{"id": "game", "name": "Trò chơi A", "group": "Trò chơi", "rule": "block"}])
    await agent.sync_once()
    for app in ("game", "game", "chrome", "game"):  # mở trò chơi, vẫn mở, chuyển đi, mở lại: hai lần bị chặn
        agent.record_sample(Sample(app, 301), 3)  # rảnh tay để không lẫn phút dùng vào kết quả
    store.set_parent_lock(True)
    for _ in range(3):  # cùng một đợt khóa máy: một lần
        agent.record_sample(Sample("chrome", 301), 3)
    await agent.sync_once()
    blocks = [(e["type"], e["subject"], e["durationSec"]) for e in client.received]
    assert blocks == [("blocked_app", "game", 0), ("blocked_app", "game", 0), ("locked", "parent", 0)]  # subject là mã ngắn (đề F3.1)
    assert all(e["policyId"] == 1 for e in client.received)  # bản chính sách đang áp dụng lúc đó


async def test_app_start_is_sent_when_the_child_begins_using_an_app_not_on_every_sample(agent: Agent, client: FakeClient) -> None:
    """Đề F3.1: app_start, subject là tên ứng dụng. Chỉ khi trẻ đang dùng thật (không rảnh tay, không khóa) và ứng dụng đổi."""
    await agent.sync_once()
    plan = [("chrome", 0), ("chrome", 0), ("word", 0), ("word", 301), ("word", 0), ("chrome", 0)]
    for app, idle in plan:  # rảnh tay quá 5 phút rồi quay lại là một lần bắt đầu mới
        agent.record_sample(Sample(app, idle), 3)
    agent.record_sample(Sample(None, 0, locked=True), 3)  # khóa máy rồi mở lại cũng vậy
    agent.record_sample(Sample("chrome", 0), 3)
    await agent.sync_once()
    starts = [(e["type"], e["subject"], e["durationSec"]) for e in client.received if e["type"] == "app_start"]
    assert starts == [("app_start", name, 0) for name in ("chrome", "word", "word", "chrome", "chrome")]


async def test_each_warning_milestone_is_sent_once_as_a_quota_warning(agent: Agent, client: FakeClient, store: LocalStore) -> None:
    """Đề F3.1: quota_warning, subject là mã ngắn (quota hay schedule)."""
    await agent.sync_once()
    so_far = 0.0
    for used in (111, 112, 116, 116.5, 119.5, 120):  # mốc 10, 10, 5, 5, 1, rồi ân hạn
        store.add_usage(TODAY, "chrome", (used - so_far) * 60)
        so_far = used
        agent.record_sample(Sample("chrome", 301), 3)
    await agent.sync_once()
    warnings = [(e["type"], e["subject"]) for e in client.received if e["type"] == "quota_warning"]
    assert warnings == [("quota_warning", "quota")] * 4


# ---- chặn tên miền ở DNS proxy (lát 5, D2) -----------------------------------------------------------------------


def _ask(rule, name: str) -> bytes | None:  # noqa: ANN001
    from ogk_agent.dns_proxy import parse_query

    from .test_dns_proxy import build_query

    data = build_query(1, name)
    return rule(parse_query(data), data)


async def test_the_agents_dns_filter_follows_the_signed_policy_and_the_enforce_switch(store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, tmp_path: Path) -> None:
    from ogk_agent.actions import TrayActions

    store.save_credentials("https://api.gioxanh.example", "dev1", "ogk_tok")
    client.policy = server_policy(domainMode="allowlist", domains=["hoc.example"])
    enforcing = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), TrayActions(), clock)
    enforcing.steady = lambda: now.steady
    await enforcing.sync_once()
    rule = enforcing.dns_filter()
    assert _ask(rule, "game.example") is not None  # chỉ cho phép: ngoài danh sách thì chặn
    assert _ask(rule, "lop5.hoc.example") is None
    assert _ask(rule, "api.gioxanh.example") is None  # máy chủ của chính Giờ Xanh: không bao giờ chặn

    log_only = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), RecordingActions(), clock)
    assert _ask(log_only.dns_filter(), "game.example") is None  # chưa --enforce: chỉ ghi nhận


async def test_no_dns_blocking_while_paused_or_after_the_policy_expired(store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, tmp_path: Path) -> None:
    from ogk_agent.actions import TrayActions

    store.save_credentials("http://server", "dev1", "ogk_tok")
    client.policy = server_policy(domains=["game.example"])
    agent = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), TrayActions(), clock)
    agent.steady = lambda: now.steady
    await agent.sync_once()
    rule = agent.dns_filter()
    assert agent.tray_ok() and _ask(rule, "game.example") is not None  # tray_ok lần đầu đặt mốc chờ Tray
    now.advance(seconds=61)
    assert agent.tray_ok() is False and _ask(rule, "game.example") is None  # tự dừng (F5.9): không lọc gì
    agent.note_tray()
    agent.tray_ok()
    now.advance(days=8)
    agent.note_tray()
    agent.tray_ok()
    assert _ask(rule, "game.example") is None  # quá 7 ngày không liên lạc (P5): chỉ nhắc, không chặn


async def test_each_blocked_name_is_reported_once_a_minute(store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, tmp_path: Path) -> None:
    from ogk_agent.actions import TrayActions

    store.save_credentials("http://server", "dev1", "ogk_tok")
    client.policy = server_policy(domains=["game.example"])
    agent = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), TrayActions(), clock)
    agent.steady = lambda: now.steady
    await agent.sync_once()
    rule = agent.dns_filter()
    for _ in range(3):  # trình duyệt hỏi A, AAAA, HTTPS liền nhau
        _ask(rule, "www.game.example")
    now.advance(seconds=61)
    agent.note_tray()
    _ask(rule, "www.game.example")
    await agent.sync_once()
    assert [(e["type"], e["subject"]) for e in client.received] == [("blocked_domain", "www.game.example")] * 2


async def test_safesearch_is_forced_only_while_blocking_for_real(store: LocalStore, client: FakeClient, clock: Clock, now: FakeNow, tmp_path: Path) -> None:
    from ogk_agent.actions import TrayActions
    from ogk_agent.dns_proxy import parse_query

    from .test_dns_proxy import build_query

    store.save_credentials("http://server", "dev1", "ogk_tok")
    query = parse_query(build_query(1, "www.google.com"))
    enforcing = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), TrayActions(), clock)
    assert enforcing.dns_rewrite()(query) == "forcesafesearch.google.com"
    log_only = Agent(AgentConfig(data_dir=tmp_path), store, client, FakeSensor(), RecordingActions(), clock)
    assert log_only.dns_rewrite()(query) is None


# ---- thời gian dùng từng trang web, ước lượng từ DNS (D6, đề F3.2) ----------------------------------------------


def _visit(rule, name: str, qtype: int = 1) -> bytes | None:  # noqa: ANN001
    from ogk_agent.dns_proxy import parse_query

    from .test_dns_proxy import build_query

    data = build_query(1, name, qtype)
    return rule(parse_query(data), data)


async def test_browser_time_is_shared_by_the_sites_the_dns_proxy_saw_and_sent_as_domain_query(
    agent: Agent, client: FakeClient, store: LocalStore, now: FakeNow
) -> None:
    await agent.sync_once()
    rule = agent.dns_filter()
    _visit(rule, "www.youtube.com")
    _visit(rule, "rr1---sn-abc.googlevideo.com", 28)  # video của YouTube, hỏi AAAA
    _visit(rule, "fonts.gstatic.com")  # phông chữ dùng chung: không phải trang
    for _ in range(40):  # 2 phút xem YouTube
        now.advance(seconds=3)
        agent.record_sample(Sample("chrome", 0), 3)
    _visit(rule, "vi.wikipedia.org")
    for _ in range(40):  # 2 phút nữa: video vẫn chạy (YouTube vẫn hỏi DNS), nên hai trang chia đôi
        now.advance(seconds=3)
        _visit(rule, "i.ytimg.com")
        agent.record_sample(Sample("chrome", 0), 3)
    assert store.site_seconds(TODAY) == {"youtube.com": 180, "wikipedia.org": 60}
    assert sum(store.site_seconds(TODAY).values()) == store.usage_seconds(TODAY)["chrome"]  # không vượt thời gian trình duyệt
    await agent.sync_once()
    sites = sorted((e["subject"], e["durationSec"]) for e in client.received if e["type"] == "domain_query")
    assert sites == [("wikipedia.org", 60), ("youtube.com", 180)]
    assert agent.meter.used_minutes() == 4  # quota chỉ tính trình duyệt, không cộng thêm thời gian các trang


async def test_no_site_time_outside_the_browser_while_idle_or_for_a_site_that_was_blocked(agent: Agent, store: LocalStore, client: FakeClient, tmp_path: Path, clock: Clock, now: FakeNow) -> None:
    from ogk_agent.actions import TrayActions

    client.policy = server_policy(domains=["game.example"])
    agent.actions = TrayActions()  # chặn thật: tên bị chặn không mở được, nên không phải "đã vào"
    await agent.sync_once()
    rule = agent.dns_filter()
    assert _visit(rule, "www.game.example") is not None
    _visit(rule, "www.youtube.com", 16)  # TXT: không phải trình duyệt mở trang
    agent.record_sample(Sample("chrome", 0), 3)
    _visit(rule, "www.youtube.com")
    agent.record_sample(Sample("minecraft", 0), 3)  # trang vẫn "đang mở" nhưng trẻ đang chơi trò khác
    agent.record_sample(Sample("chrome", 301), 3)  # rảnh tay quá 5 phút
    agent.record_sample(Sample("chrome", 0, locked=True), 3)  # máy khóa
    assert store.site_seconds(TODAY) == {}


async def test_site_time_stops_while_the_agent_is_paused_for_a_missing_tray(agent: Agent, store: LocalStore, now: FakeNow) -> None:
    await agent.sync_once()
    rule = agent.dns_filter()
    agent.tray_ok()
    _visit(rule, "www.youtube.com")
    now.advance(seconds=61)
    assert agent.tray_ok() is False  # tự dừng (F5.9): quên luôn các trang đang nhớ
    _visit(rule, "vi.wikipedia.org")  # lúc dừng cũng không nhớ gì
    agent.note_tray()
    agent.record_sample(Sample("chrome", 0), 3)
    assert store.site_seconds(TODAY) == {}


# ---- nhắc nghỉ mắt 20-20-20 (G1, đề F3.7) -------------------------------------------------------------------


def test_every_20_minutes_of_continuous_use_brings_one_eye_break_reminder(agent: Agent) -> None:
    for _ in range(399):  # 19 phút 57 giây
        agent.record_sample(Sample("chrome", 0), 3)
    assert agent.view()["eyeBreaks"] == 0
    agent.record_sample(Sample("chrome", 0), 3)  # tròn 20 phút
    assert agent.view()["eyeBreaks"] == 1
    for _ in range(399):
        agent.record_sample(Sample("chrome", 0), 3)
    assert agent.eye_breaks == 1  # đếm lại từ đầu sau mỗi lần nhắc


def test_leaving_the_computer_or_locking_it_counts_as_the_break(agent: Agent) -> None:
    for _ in range(300):  # 15 phút
        agent.record_sample(Sample("chrome", 0), 3)
    agent.record_sample(Sample("chrome", 301), 3)  # rời máy quá 5 phút
    for _ in range(300):
        agent.record_sample(Sample("chrome", 0), 3)
    agent.record_sample(Sample(None, 0, locked=True), 3)  # khóa máy
    for _ in range(300):
        agent.record_sample(Sample("chrome", 0), 3)
    assert agent.eye_breaks == 0  # chưa lần nào dùng liền 20 phút
