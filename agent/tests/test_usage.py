"""Bộ đếm giờ: cộng dồn từng giây, chỉ báo lên máy chủ những phút tròn, không bao giờ báo trùng."""

from __future__ import annotations

from datetime import datetime, timezone

from ogk_agent.clock import Clock
from ogk_agent.store import LocalStore
from ogk_agent.usage import UsageMeter

from .conftest import FakeNow

DAY = "2026-10-22"


def make(store: LocalStore, clock: Clock) -> UsageMeter:
    return UsageMeter(store, clock)


def test_used_minutes_sums_every_app_today(store: LocalStore, clock: Clock) -> None:
    meter = make(store, clock)
    meter.record("chrome", 90)
    meter.record("game", 30)
    assert meter.used_minutes() == 2.0
    assert meter.used_by_app_minutes() == {"chrome": 1.5, "game": 0.5}


def test_flush_reports_only_whole_minutes_and_keeps_the_remainder(store: LocalStore, clock: Clock) -> None:
    meter = make(store, clock)
    meter.record("chrome", 130)  # 2 phút 10 giây
    assert meter.flush() == 1
    [event] = store.outbox_batch(10)
    assert (event["type"], event["subject"], event["durationSec"]) == ("app_stop", "chrome", 120)
    assert meter.flush() == 0  # gọi lại ngay: không có gì mới, không báo trùng
    meter.record("chrome", 50)  # 10 + 50 = đủ thêm một phút
    assert meter.flush() == 1
    assert [e["durationSec"] for e in store.outbox_batch(10)] == [120, 60]


def test_nothing_is_reported_below_one_minute(store: LocalStore, clock: Clock) -> None:
    meter = make(store, clock)
    meter.record("chrome", 59)
    assert meter.flush() == 0
    assert store.outbox_count() == 0


def test_every_event_gets_its_own_id_so_the_server_can_drop_resends(store: LocalStore, clock: Clock) -> None:
    meter = make(store, clock)
    meter.record("a", 60)
    meter.record("b", 60)
    meter.flush()
    ids = [e["clientEventId"] for e in store.outbox_batch(10)]
    assert len(ids) == 2 and len(set(ids)) == 2


def test_event_time_is_now_for_today(store: LocalStore, clock: Clock, now: FakeNow) -> None:
    meter = make(store, clock)
    meter.record("chrome", 60)
    meter.flush()
    [event] = store.outbox_batch(10)
    assert event["ts"] == "2026-10-22T13:30:00Z"


def test_minutes_from_yesterday_are_stamped_inside_yesterday(store: LocalStore, clock: Clock, now: FakeNow) -> None:
    """Gửi muộn sau nửa đêm: máy chủ tính theo ngày của sự kiện, nên phải đóng dấu giờ trong ngày hôm qua."""
    meter = make(store, clock)
    meter.record("chrome", 120)  # ghi lúc 20:30 ngày 22
    now.advance(hours=6)  # 02:30 ngày 23 giờ Việt Nam
    meter.flush()
    [event] = store.outbox_batch(10)
    stamped = datetime.fromisoformat(event["ts"].replace("Z", "+00:00"))
    assert clock.local_date(stamped).isoformat() == DAY
    assert stamped <= datetime(2026, 10, 22, 16, 59, tzinfo=timezone.utc)


def test_used_today_ignores_other_days(store: LocalStore, clock: Clock, now: FakeNow) -> None:
    meter = make(store, clock)
    meter.record("chrome", 600)
    now.advance(hours=6)  # sang ngày mới
    assert meter.used_minutes() == 0
