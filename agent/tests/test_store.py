"""Kho dữ liệu cục bộ ("sổ tay" của agent)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from ogk_agent.store import LocalStore

DAY = "2026-10-22"
MOMENT = datetime(2026, 10, 22, 13, 30, tzinfo=timezone.utc)


def test_new_store_is_unpaired(store: LocalStore) -> None:
    assert store.state == "unpaired"
    assert store.credentials() is None


def test_saving_credentials_activates_the_device(store: LocalStore) -> None:
    store.save_credentials("http://server", "dev1", "ogk_token")
    assert store.state == "active"
    creds = store.credentials()
    assert (creds.server_url, creds.device_id, creds.token) == ("http://server", "dev1", "ogk_token")


def test_policy_roundtrip_and_version(store: LocalStore) -> None:
    assert store.policy() is None
    assert store.policy_version() == 0
    store.save_policy(3, {"dailyQuota": {"T5": 90}})
    assert store.policy() == {"dailyQuota": {"T5": 90}}
    assert store.policy_version() == 3


def test_bonus_only_counts_for_its_own_day(store: LocalStore) -> None:
    store.add_bonus(DAY, 15)
    store.add_bonus(DAY, 10)
    assert store.bonus_for(DAY) == 25
    assert store.bonus_for("2026-10-23") == 0


def test_raise_bonus_never_lowers_what_the_agent_already_applied(store: LocalStore) -> None:
    store.add_bonus(DAY, 30)
    store.raise_bonus(DAY, 10)  # máy chủ báo thấp hơn (lệnh chưa kịp ghi): giữ 30
    assert store.bonus_for(DAY) == 30
    store.raise_bonus(DAY, 45)
    assert store.bonus_for(DAY) == 45


def test_temporary_allowance_expires(store: LocalStore) -> None:
    store.allow_app("game", MOMENT + timedelta(minutes=30))
    assert store.allowed_apps(MOMENT) == {"game"}
    assert store.allowed_apps(MOMENT + timedelta(minutes=31)) == set()


def test_usage_accumulates_per_app(store: LocalStore) -> None:
    store.add_usage(DAY, "chrome", 40)
    store.add_usage(DAY, "chrome", 25)
    store.add_usage(DAY, "game", 10)
    assert store.usage_seconds(DAY) == {"chrome": 65, "game": 10}


def test_reporting_moves_minutes_to_the_outbox_in_one_step(store: LocalStore) -> None:
    store.add_usage(DAY, "chrome", 190)
    store.report(DAY, "chrome", 3, "2026-10-22T13:30:00Z", "evt1")
    assert store.unreported_rows() == [(DAY, "chrome", 10)]  # còn 10 giây chưa đủ một phút
    [event] = store.outbox_batch(10)
    assert event == {"clientEventId": "evt1", "ts": "2026-10-22T13:30:00Z", "type": "app_stop", "subject": "chrome", "durationSec": 180, "policyId": None}
    store.outbox_delete(["evt1"])
    assert store.outbox_count() == 0


def test_outbox_keeps_insertion_order_and_respects_limit(store: LocalStore) -> None:
    for i in range(5):
        store.add_usage(DAY, f"app{i}", 60)
        store.report(DAY, f"app{i}", 1, "2026-10-22T13:30:00Z", f"e{i}")
    assert [e["clientEventId"] for e in store.outbox_batch(3)] == ["e0", "e1", "e2"]


def test_site_minutes_go_out_as_domain_query_and_never_mix_with_app_minutes(store: LocalStore) -> None:
    store.add_usage(DAY, "chrome", 120)
    store.add_site_usage(DAY, "youtube.com", 100)
    store.add_site_usage(DAY, "youtube.com", 30)
    assert store.usage_seconds(DAY) == {"chrome": 120}  # quota chỉ đọc bảng ứng dụng: không tính hai lần
    store.report(DAY, "youtube.com", 2, "2026-10-22T13:30:00Z", "evt1", 4, "domain_query")
    assert store.outbox_batch(5) == [
        {"clientEventId": "evt1", "ts": "2026-10-22T13:30:00Z", "type": "domain_query", "subject": "youtube.com", "durationSec": 120, "policyId": 4}
    ]
    assert store.unreported_rows("domain_query") == [(DAY, "youtube.com", 10)]
    assert store.unreported_rows() == [(DAY, "chrome", 120)]


def test_wipe_collected_clears_usage_outbox_and_bonus_but_keeps_pairing_and_policy(store: LocalStore) -> None:
    store.save_credentials("http://server", "dev1", "ogk_token")
    store.save_policy(2, {"x": 1})
    store.add_usage(DAY, "chrome", 120)
    store.report(DAY, "chrome", 2, "2026-10-22T13:30:00Z", "evt1")
    store.add_bonus(DAY, 20)
    store.add_site_usage(DAY, "youtube.com", 90)
    store.save_usage_elsewhere(DAY, {"chrome": 600})
    store.wipe_collected()
    assert store.usage_elsewhere(DAY) == {}
    assert store.usage_seconds(DAY) == {}
    assert store.site_seconds(DAY) == {}
    assert store.outbox_count() == 0
    assert store.bonus_for(DAY) == 0
    assert store.credentials() is not None
    assert store.policy_version() == 2


def test_stop_managing_drops_collected_data_and_marks_revoked(store: LocalStore) -> None:
    store.save_credentials("http://server", "dev1", "ogk_token")
    store.add_usage(DAY, "chrome", 120)
    store.stop_managing()
    assert store.state == "revoked"
    assert store.usage_seconds(DAY) == {}
    assert store.outbox_count() == 0


def test_prune_forgets_old_days(store: LocalStore) -> None:
    store.add_usage("2026-10-01", "chrome", 600)
    store.add_usage(DAY, "chrome", 60)
    store.prune(keep_from=DAY)
    assert store.usage_seconds("2026-10-01") == {}
    assert store.usage_seconds(DAY) == {"chrome": 60}


def test_data_survives_reopening_the_file(tmp_path: Path) -> None:
    path = tmp_path / "agent.db"
    first = LocalStore(path)
    first.save_credentials("http://server", "dev1", "ogk_token")
    first.add_usage(DAY, "chrome", 75)
    first.close()
    second = LocalStore(path)
    assert second.state == "active"
    assert second.usage_seconds(DAY) == {"chrome": 75}
    second.close()


def test_applied_commands_are_remembered(store: LocalStore) -> None:
    assert not store.was_applied("c1")
    store.mark_applied("c1")
    store.mark_applied("c1")  # đánh dấu lại không lỗi
    assert store.was_applied("c1")


def test_unpair_forgets_everything(store: LocalStore) -> None:
    store.save_credentials("http://server", "dev1", "ogk_token")
    store.save_policy(2, {"x": 1})
    store.add_usage(DAY, "chrome", 60)
    store.mark_applied("c1")
    store.unpair()
    assert store.state == "unpaired"
    assert store.credentials() is None
    assert store.policy() is None
    assert store.usage_seconds(DAY) == {}
    assert not store.was_applied("c1")


def test_an_old_outbox_is_converted_and_keeps_its_unsent_events(tmp_path: Path) -> None:
    """Đề F3.1: hàng đợi bản cũ (at, kind, name, minutes) đổi sang lược đồ mới mà không mất sự kiện nào chưa gửi."""
    import sqlite3

    path = tmp_path / "agent.db"
    old = sqlite3.connect(path)
    old.execute(
        "CREATE TABLE outbox (seq INTEGER PRIMARY KEY AUTOINCREMENT, client_event_id TEXT NOT NULL UNIQUE, "
        "at TEXT NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL, minutes INTEGER NOT NULL)"
    )
    old.execute("INSERT INTO outbox (client_event_id, at, kind, name, minutes) VALUES ('e1', '2026-10-22T13:30:00Z', 'app', 'chrome', 3)")
    old.execute("INSERT INTO outbox (client_event_id, at, kind, name, minutes) VALUES ('e2', '2026-10-22T13:31:00Z', 'blocked_app', 'game', 0)")
    old.commit()
    old.close()
    store = LocalStore(path)
    try:
        assert store.outbox_batch(10) == [
            {"clientEventId": "e1", "ts": "2026-10-22T13:30:00Z", "type": "app_stop", "subject": "chrome", "durationSec": 180, "policyId": None},
            {"clientEventId": "e2", "ts": "2026-10-22T13:31:00Z", "type": "blocked_app", "subject": "game", "durationSec": 0, "policyId": None},
        ]
    finally:
        store.close()
    LocalStore(path).close()  # mở lại lần hai: đã chuyển rồi thì không làm gì


def test_usage_on_other_machines_only_counts_for_its_own_day(store: LocalStore) -> None:
    store.save_usage_elsewhere(DAY, {"chrome": 600})
    assert store.usage_elsewhere(DAY) == {"chrome": 600}
    assert store.usage_elsewhere("2026-10-23") == {}
    store.prune("2026-10-23")
    assert store.usage_elsewhere(DAY) == {}
