"""Bộ quyết định cho dùng / nhắc / chặn. Các quy tắc phản chiếu web (web/src/data/schedule.ts và selectors.ts)."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from ogk_agent.policy import Decision, evaluate

VN = ZoneInfo("Asia/Ho_Chi_Minh")
DAYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def at(hhmm: str, *, day: int = 22) -> datetime:
    """Giờ địa phương trong tháng 10/2026. Ngày 22/10/2026 là thứ Năm (T5)."""
    hour, minute = (int(x) for x in hhmm.split(":"))
    return datetime(2026, 10, day, hour, minute, tzinfo=VN)


def make_policy(**overrides) -> dict:  # noqa: ANN003
    base = {
        "quotaMode": "same",
        "dailyQuota": {d: 120 for d in DAYS},
        "reminderMinutes": 10,
        "schedules": [],
        "apps": [],
        "domainMode": "blocklist",
        "domains": [],
        "notifyNewApps": True,
    }
    base.update(overrides)
    return base


def decide(policy: dict, *, now: str = "15:00", used: float = 0, by_app: dict | None = None, bonus: int = 0, app: str | None = None, allowed=()) -> Decision:  # noqa: ANN001
    return evaluate(policy, now=at(now), used_minutes=used, used_by_app=by_app or {}, bonus_minutes=bonus, app=app, allowed_apps=set(allowed))


def schedule(kind: str, start: str, end: str, days: list[str] | None = None, sid: str = "s1") -> dict:
    return {"id": sid, "name": "Giờ ngủ" if kind == "lock" else "Giờ học", "kind": kind, "from": start, "to": end, "days": days or list(DAYS)}


# ---- quota -------------------------------------------------------------------------------------


def test_allows_when_quota_left() -> None:
    d = decide(make_policy(), used=30)
    assert d.state == "allow"
    assert d.remaining_minutes == 90


def test_remaining_rounds_up_so_child_is_never_told_zero_early() -> None:
    assert decide(make_policy(), used=119.2).remaining_minutes == 1


def test_blocks_device_when_quota_used_up() -> None:
    d = decide(make_policy(), used=121)
    assert (d.state, d.scope) == ("block", "device")
    assert d.remaining_minutes == 0
    assert "hết giờ" in d.reason.lower()


def test_bonus_minutes_extend_quota() -> None:
    policy = make_policy()
    assert decide(policy, used=121).state == "block"
    assert decide(policy, used=121, bonus=30).remaining_minutes == 29


def test_zero_quota_day_blocks_everything() -> None:
    quota = {d: 120 for d in DAYS} | {"T5": 0}
    assert decide(make_policy(dailyQuota=quota)).state == "block"


def test_quota_follows_the_weekday() -> None:
    quota = {d: 120 for d in DAYS} | {"T5": 45}
    assert decide(make_policy(dailyQuota=quota)).remaining_minutes == 45


# ---- khung giờ khóa máy ---------------------------------------------------------------------------


def test_lock_schedule_blocks_device_inside_window() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "23:00")])
    d = decide(policy, now="22:00")
    assert (d.state, d.scope) == ("block", "device")
    assert "Giờ ngủ" in d.reason


def test_lock_window_start_is_inclusive_and_end_is_exclusive() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "23:00")])
    assert decide(policy, now="20:59").state != "block"
    assert decide(policy, now="21:00").warning == 0  # 60 giây ân hạn để lưu bài
    assert decide(policy, now="21:01").state == "block"
    assert decide(policy, now="22:59").state == "block"
    assert decide(policy, now="23:00").state != "block"


def test_lock_schedule_ignores_days_not_selected() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "23:00", days=["T2", "T3"])])  # hôm nay là T5
    assert decide(policy, now="22:00").state == "allow"


def test_overnight_lock_covers_evening_and_early_morning_of_a_selected_day() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "07:00", days=["T5"])])
    assert decide(policy, now="21:30").state == "block"  # tối T5
    assert decide(policy, now="06:30").state == "block"  # sáng T5 (web hiểu khung này khóa cả sáng sớm của ngày được chọn)
    assert decide(policy, now="12:00").state == "allow"


def test_block_games_schedule_alone_never_locks_the_device() -> None:
    policy = make_policy(schedules=[schedule("block-games", "19:00", "21:00")])
    assert decide(policy, now="20:00").state == "allow"


# ---- quy tắc theo ứng dụng ---------------------------------------------------------------------------


def app_entry(app_id: str, rule: str = "allow", **extra) -> dict:  # noqa: ANN003
    return {"id": app_id, "name": app_id, "group": "Trò chơi", "rule": rule, **extra}


def test_unknown_app_is_allowed() -> None:
    assert decide(make_policy(apps=[app_entry("game")]), app="notepad").state == "allow"


def test_blocked_app_is_blocked_only_for_that_app() -> None:
    policy = make_policy(apps=[app_entry("game", "block")])
    d = decide(policy, app="game")
    assert (d.state, d.scope) == ("block", "app")
    assert decide(policy, app="notepad").state == "allow"


def test_temporarily_allowed_app_skips_its_rules() -> None:
    policy = make_policy(apps=[app_entry("game", "block")])
    assert decide(policy, app="game", allowed={"game"}).state == "allow"


def test_app_blocked_by_an_active_schedule() -> None:
    policy = make_policy(schedules=[schedule("block-games", "19:00", "21:00")], apps=[app_entry("game", "limit", limitMinutes=60, blockedBy="s1")])
    d = decide(policy, now="20:00", app="game")
    assert (d.state, d.scope) == ("block", "app")
    assert "Giờ học" in d.reason
    assert decide(policy, now="21:30", app="game").state == "allow"


def test_app_limit_blocks_when_reached() -> None:
    policy = make_policy(apps=[app_entry("game", "limit", limitMinutes=60)])
    assert decide(policy, app="game", by_app={"game": 59.5}).state == "allow"
    d = decide(policy, app="game", by_app={"game": 60})
    assert (d.state, d.scope) == ("block", "app")


def test_device_lock_wins_over_app_rules() -> None:
    policy = make_policy(apps=[app_entry("game", "block")])
    assert decide(policy, used=121, app="game").scope == "device"


# ---- nhắc giờ -------------------------------------------------------------------------------------------


def test_reminds_when_quota_is_about_to_run_out() -> None:
    d = decide(make_policy(), used=112)
    assert d.state == "remind"
    assert d.remaining_minutes == 8


def test_the_10_5_1_minute_warnings_stay_on_even_when_the_parents_reminder_is_off() -> None:
    """Đề F1.4 bắt buộc ba mốc 10, 5, 1 phút; mốc nhắc của phụ huynh chỉ thêm một mốc sớm hơn."""
    off = make_policy(reminderMinutes=0)
    assert decide(off, used=105).state == "allow"  # còn 15 phút
    assert decide(off, used=118).warning == 5
    assert decide(make_policy(reminderMinutes=30), used=100).warning == 30


def test_quota_warnings_step_through_10_5_and_1_minutes() -> None:
    marks = [decide(make_policy(), used=used).warning for used in (109, 110, 114, 115, 116, 118.9, 119, 119.5)]
    assert marks == [None, 10, 10, 5, 5, 5, 1, 1]


def test_lock_warnings_step_through_10_5_and_1_minutes() -> None:
    policy = make_policy(reminderMinutes=0, schedules=[schedule("lock", "21:00", "23:00")])
    marks = [decide(policy, now=t).warning for t in ("20:49", "20:50", "20:55", "20:59")]
    assert marks == [None, 10, 5, 1]


def test_the_more_urgent_warning_wins() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "23:00")])
    d = decide(policy, now="20:52", used=117)  # giờ khóa còn 8 phút, quota còn 3 phút
    assert (d.warning, d.reason) == (5, "Còn 3 phút là hết giờ hôm nay.")


def test_running_out_of_quota_gives_60_seconds_to_save_work_then_locks() -> None:
    d = decide(make_policy(), used=120)
    assert (d.state, d.warning, d.remaining_minutes) == ("remind", 0, 0)
    assert "60 giây" in d.reason
    assert "20 giây" in decide(make_policy(), used=120 + 40 / 60).reason
    assert decide(make_policy(), used=121).state == "block"


def test_the_early_morning_part_of_an_overnight_lock_has_no_grace() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "07:00")])
    assert decide(policy, now="00:00").state == "block"  # đoạn sau nửa đêm không phải lúc bắt đầu khung
    assert decide(policy, now="06:30").state == "block"


def test_reminds_before_upcoming_lock() -> None:
    policy = make_policy(schedules=[schedule("lock", "21:00", "23:00")])
    d = decide(policy, now="20:55")
    assert d.state == "remind"
    assert "21:00" in d.reason
    assert decide(policy, now="20:30").state == "allow"  # còn 30 phút, chưa tới lúc nhắc


def test_the_parents_lock_beats_everything_and_has_no_grace() -> None:
    policy = make_policy(apps=[app_entry("chrome", "allow")])
    d = evaluate(policy, now=at("15:00"), used_minutes=0, used_by_app={}, bonus_minutes=0, app="chrome", allowed_apps={"chrome"}, parent_locked=True)
    assert (d.state, d.scope, d.warning) == ("block", "device", None)
    assert d.remaining_minutes == 120  # còn giờ nhưng vẫn khóa: trẻ thấy rõ là do bố mẹ khóa, không phải hết giờ


def test_no_reminder_while_already_blocked() -> None:
    assert decide(make_policy(), used=121).state == "block"


# ---- ngân sách theo nhóm ứng dụng (F3, đề F1.6) ---------------------------------------------------------------

GROUPED = [
    {"id": "minecraft", "name": "Minecraft", "group": "Trò chơi", "rule": "allow"},
    {"id": "roblox", "name": "Roblox", "group": "Trò chơi", "rule": "allow"},
    {"id": "olm", "name": "OLM", "group": "Học tập", "rule": "allow"},
    {"id": "chrome", "name": "Chrome", "group": "Công cụ", "rule": "allow"},
]


def test_games_have_their_own_45_minute_counter_shared_by_every_game() -> None:
    policy = make_policy(apps=GROUPED, groupBudgets={"Trò chơi": 45})
    used = {"minecraft": 30, "roblox": 15, "chrome": 10}
    blocked = decide(policy, used=55, by_app=used, app="roblox")
    assert (blocked.state, blocked.scope) == ("block", "app") and "45 phút hôm nay cho nhóm Trò chơi" in blocked.reason
    assert decide(policy, used=55, by_app=used, app="chrome").state == "allow"  # nhóm khác vẫn dùng, quota chung còn 65 phút
    assert decide(policy, used=55, by_app=used, app="roblox", allowed=["roblox"]).state == "allow"  # bố mẹ cho mở tạm thì thắng


def test_the_game_budget_warns_at_10_5_and_1_minutes_left() -> None:
    policy = make_policy(apps=GROUPED, groupBudgets={"Trò chơi": 45})
    warn = decide(policy, used=35, by_app={"minecraft": 35}, app="minecraft")
    assert (warn.state, warn.warning, warn.cause) == ("remind", 10, "group") and "Còn 10 phút cho nhóm Trò chơi" in warn.reason


def test_learning_is_not_counted_and_still_works_after_the_daily_quota_is_used_up() -> None:
    policy = make_policy(apps=GROUPED, quotaFreeGroups=["Học tập"])
    used = {"chrome": 125, "olm": 90}  # quá quota 5 phút: đã qua 60 giây ân hạn
    assert decide(policy, used=215, by_app=used, app="olm").state == "allow"  # hết quota chung nhưng học tập không bị chặn
    other = decide(policy, used=215, by_app=used, app="chrome")
    assert (other.state, other.scope, other.cause) == ("block", "device", "quota")
    assert decide(policy, used=150, by_app={"chrome": 100, "olm": 50}, app="chrome").remaining_minutes == 20  # chỉ 100 phút tính vào quota


def test_bedtime_still_locks_even_a_learning_app() -> None:
    policy = make_policy(apps=GROUPED, quotaFreeGroups=["Học tập"], schedules=[schedule("lock", "21:00", "06:30")])
    late = decide(policy, now="22:00", used=10, by_app={"olm": 10}, app="olm")
    assert (late.state, late.scope, late.cause) == ("block", "device", "schedule")


def test_an_old_policy_without_group_budgets_behaves_as_before() -> None:
    policy = make_policy(apps=GROUPED)
    assert decide(policy, used=125, by_app={"olm": 125}, app="olm").scope == "device"  # mọi nhóm tính vào quota như cũ


# ---- tạm nghỉ của phụ huynh (đề F4, điểm cộng) ----------------------------------------------------


def paused(policy: dict, *, now: str = "15:00", until: str = "17:00", used: float = 0, by_app: dict | None = None, app: str | None = None,
           parent_locked: bool = False) -> Decision:
    return evaluate(policy, now=at(now), used_minutes=used, used_by_app=by_app or {}, bonus_minutes=0, app=app, parent_locked=parent_locked,
                    paused_until=at(until))


def test_a_pause_lifts_quota_lock_hours_and_time_limits_until_it_ends() -> None:
    game = {"id": "game", "name": "Game", "group": "Trò chơi", "rule": "limit", "limitMinutes": 30}
    p = make_policy(schedules=[schedule("lock", "14:00", "18:00")], apps=[game], groupBudgets={"Trò chơi": 40})
    d = paused(p, used=500, by_app={"game": 100}, app="game")
    assert (d.state, d.cause) == ("allow", "pause") and "17:00" in d.reason
    assert decide(p, used=500, by_app={"game": 100}, app="game").state == "block"  # không tạm nghỉ thì vẫn khóa
    assert paused(p, now="17:00", used=500).state == "block"  # tới giờ hết tạm nghỉ là tính lại ngay


def test_a_pause_still_blocks_apps_the_parent_blocked_outright() -> None:
    d = paused(make_policy(apps=[{"id": "bad", "name": "Bad", "group": "Khác", "rule": "block"}]), app="bad")
    assert (d.state, d.scope, d.cause) == ("block", "app", "app")


def test_the_child_is_warned_before_the_pause_ends() -> None:
    d = paused(make_policy(), now="16:52", until="17:00")
    assert (d.state, d.warning, d.cause) == ("remind", 10, "pause") and "8 phút" in d.reason


def test_the_parents_lock_beats_a_pause() -> None:
    d = paused(make_policy(), parent_locked=True)
    assert (d.state, d.scope, d.cause) == ("block", "device", "parent")
