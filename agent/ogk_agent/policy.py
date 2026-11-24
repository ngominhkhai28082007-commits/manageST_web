"""Bộ quyết định (Policy Enforcer): với chính sách hiện có, hôm nay đã dùng bao nhiêu và đang mở ứng dụng nào,
máy trẻ nên được dùng, được nhắc, hay bị chặn.

Hàm thuần: không đọc giờ máy, không chạm mạng hay đĩa, nên thử được từng tình huống.
Các quy tắc phản chiếu web (web/src/data/schedule.ts, selectors.ts) để dashboard và máy trẻ không bao giờ hiểu khác nhau,
trừ chuỗi cảnh báo 10/5/1 phút và 60 giây ân hạn (đề F1.4): chỉ agent có, bản mô phỏng trên web vẫn một mốc nhắc."""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

DAY_KEYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
MINUTES_PER_DAY = 1440
#: Đề F1.4: luôn cảnh báo trước 10, 5 và 1 phút. Mốc nhắc phụ huynh chọn (`reminderMinutes`) thêm một mốc nữa nếu khác.
WARNING_MINUTES = (10, 5, 1)
#: Đề F1.4: hết giờ hoặc tới giờ khóa thì còn chừng này giây để lưu bài rồi mới khóa.
GRACE_SECONDS = 60
#: Chính sách "chưa có gì": dùng khi máy chưa tải được chính sách lần nào. Không giới hạn gì, không nhắc gì.
EMPTY_POLICY = {"dailyQuota": dict.fromkeys(DAY_KEYS, MINUTES_PER_DAY), "reminderMinutes": 0, "schedules": [], "apps": []}


@dataclass(frozen=True)
class Decision:
    state: Literal["allow", "remind", "block"]
    #: Chỉ có khi state == "block": khóa cả máy, hay chỉ chặn ứng dụng đang mở.
    scope: Literal["device", "app"] | None = None
    #: Câu giải thích để hiện cho trẻ ("lý do bị chặn" là một phần của Quy định 4).
    reason: str = ""
    #: Quota còn lại hôm nay, làm tròn LÊN để trẻ không bị báo "0 phút" khi còn vài giây.
    remaining_minutes: int = 0
    #: Chỉ có khi state == "remind": đang ở mốc cảnh báo nào (10, 5, 1 phút), 0 là đang trong 60 giây ân hạn.
    #: Tray báo cho trẻ một lần mỗi khi mốc đổi, không báo lại mỗi phút.
    warning: int | None = None
    #: Vì sao nhắc hay chặn, dạng mã ngắn: quota, schedule, parent, app, tampered. Thành `subject` của sự kiện locked và
    #: quota_warning (đề F3.1 muốn subject là mã ngắn, không phải câu chữ).
    cause: str | None = None


def _minutes(hhmm: str) -> int:
    hour, _, minute = hhmm.partition(":")
    return int(hour) * 60 + int(minute or 0)


def _windows(schedule: Mapping) -> list[tuple[int, int]]:
    """Khung giờ trong ngày được chọn, tính bằng phút từ 00:00.
    Khung qua nửa đêm (21:00 -> 07:00) khóa cả buổi sáng sớm lẫn buổi tối của ngày đó, giống thanh "Hôm nay sẽ như thế này" trên web."""
    start, end = _minutes(schedule["from"]), _minutes(schedule["to"])
    return [(start, end)] if start < end else [(start, MINUTES_PER_DAY), (0, end)]


def _seconds_of_day(now: datetime) -> float:
    return now.hour * 3600 + now.minute * 60 + now.second + now.microsecond / 1e6


def _milestone(minutes_left: float, reminder_minutes: int) -> int | None:
    """Mốc cảnh báo nhỏ nhất mà thời gian còn lại đã chạm tới: còn 7 phút là mốc 10, còn 3 phút là mốc 5."""
    marks = {*WARNING_MINUTES, reminder_minutes} - {0}
    reached = [m for m in marks if minutes_left <= m]
    return min(reached) if reached else None


def _lock_grace_left(schedule: Mapping, now: datetime) -> float | None:
    """Số giây ân hạn còn lại nếu khung khóa vừa bắt đầu chưa tới 60 giây. Đoạn sáng sớm của khung qua nửa đêm
    không phải lúc bắt đầu, nên không có ân hạn (trẻ mở máy lúc 06:00 trong giờ ngủ thì khóa luôn)."""
    started = _seconds_of_day(now) - _minutes(schedule["from"]) * 60
    return GRACE_SECONDS - started if 0 <= started < GRACE_SECONDS else None


def _is_active(schedule: Mapping, now: datetime) -> bool:
    if DAY_KEYS[now.weekday()] not in schedule["days"]:
        return False
    minute = now.hour * 60 + now.minute
    return any(start <= minute < end for start, end in _windows(schedule))


def _app_block(
    policy: Mapping, app: str, now: datetime, used_by_app: Mapping[str, float]
) -> str | None:
    entry = next((a for a in policy["apps"] if a["id"] == app), None)
    if entry is None:
        return None  # ứng dụng chưa có trong danh sách: cho dùng, phụ huynh sẽ phân loại sau
    if entry["rule"] == "block":
        return "Bố mẹ đã chặn ứng dụng này."
    linked = next((s for s in policy["schedules"] if s["id"] == entry.get("blockedBy")), None)
    if linked is not None and _is_active(linked, now):
        what = "trò chơi" if linked["kind"] == "block-games" and entry["group"] == "Trò chơi" else "ứng dụng này"
        return f"{linked['name']}: chặn {what} từ {linked['from']} đến {linked['to']}."
    limit = entry.get("limitMinutes")
    if entry["rule"] == "limit" and limit is not None and used_by_app.get(app, 0) >= limit:
        return f"Bạn đã dùng hết {limit} phút hôm nay cho ứng dụng này."
    budget = policy.get("groupBudgets", {}).get(entry["group"])
    if budget is not None and group_minutes(policy, entry["group"], used_by_app) >= budget:
        return f"Bạn đã dùng hết {budget} phút hôm nay cho nhóm {entry['group']}."
    return None


def _group_of(policy: Mapping, app: str | None) -> str | None:
    return next((a["group"] for a in policy.get("apps", ()) if a["id"] == app), None)


def group_minutes(policy: Mapping, group: str, used_by_app: Mapping[str, float]) -> float:
    """Bộ đếm riêng của một nhóm ứng dụng hôm nay (đề F1.6), độc lập với quota chung."""
    members = {a["id"] for a in policy.get("apps", ()) if a["group"] == group}
    return sum(minutes for app, minutes in used_by_app.items() if app in members)


def minutes_toward_quota(policy: Mapping, used_minutes: float, used_by_app: Mapping[str, float]) -> float:
    """Phút tính vào quota chung: bỏ các nhóm "không tính vào quota" (vd học tập). Giống máy chủ (`policy.minutes_toward_quota`) và web."""
    free = set(policy.get("quotaFreeGroups", ()))
    if not free:
        return used_minutes
    return used_minutes - sum(m for app, m in used_by_app.items() if _group_of(policy, app) in free)


def quota_for(policy: Mapping, now: datetime, bonus_minutes: int = 0) -> int:
    """Quota của hôm nay (phút), đã cộng giờ thưởng. Dùng chung cho quyết định và cho màn hình của trẻ, để hai nơi không lệch nhau."""
    return policy["dailyQuota"][DAY_KEYS[now.weekday()]] + bonus_minutes


def upcoming_lock(policy: Mapping, now: datetime) -> Mapping | None:
    """Khung khóa máy gần nhất sẽ bắt đầu trong phần còn lại của hôm nay."""
    minute = now.hour * 60 + now.minute
    today = DAY_KEYS[now.weekday()]
    later = [s for s in policy["schedules"] if s["kind"] == "lock" and today in s["days"] and _minutes(s["from"]) > minute]
    return min(later, key=lambda s: _minutes(s["from"]), default=None)


def _paused(policy: Mapping, now: datetime, until: datetime, app: str | None, allowed_apps: Collection[str], remaining: int) -> Decision:
    """Tạm nghỉ của phụ huynh: bỏ mọi giới hạn **thời gian** (quota, giờ khóa, giới hạn từng ứng dụng, ngân sách nhóm). Ứng dụng bị
    chặn hẳn vẫn bị chặn (trang web bị chặn cũng vậy, ở DNS proxy): tạm nghỉ là cho chơi thêm, không phải mở mọi thứ."""
    entry = next((a for a in policy["apps"] if a["id"] == app), None)
    if entry is not None and entry["rule"] == "block" and app not in allowed_apps:
        return Decision("block", "app", "Bố mẹ đã chặn ứng dụng này.", remaining, cause="app")
    end = until.strftime("%H:%M")
    left = (until - now).total_seconds() / 60
    mark = _milestone(left, policy["reminderMinutes"])
    if mark is not None:
        return Decision("remind", None, f"Còn {math.ceil(left)} phút là hết tạm nghỉ của bố mẹ ({end}), sau đó máy tính giờ như cũ.",
                        remaining, mark, cause="pause")
    return Decision("allow", None, f"Bố mẹ cho tạm nghỉ tới {end}: không tính giới hạn thời gian.", remaining, cause="pause")


def evaluate(
    policy: Mapping,
    *,
    now: datetime,
    used_minutes: float,
    used_by_app: Mapping[str, float],
    bonus_minutes: int,
    app: str | None,
    allowed_apps: Collection[str] = (),
    parent_locked: bool = False,
    paused_until: datetime | None = None,
) -> Decision:
    """`now` là giờ địa phương của gia đình (có múi giờ). `allowed_apps` là các ứng dụng phụ huynh vừa duyệt cho mở tạm.
    `parent_locked`: phụ huynh vừa bấm "Khóa ngay". `paused_until`: đang "tạm nghỉ của phụ huynh" tới lúc này (cùng múi giờ với `now`)."""
    quota = quota_for(policy, now, bonus_minutes)
    used_minutes = minutes_toward_quota(policy, used_minutes, used_by_app)
    remaining = max(0, math.ceil(quota - used_minutes))
    group = _group_of(policy, app)
    quota_free = group is not None and group in policy.get("quotaFreeGroups", ())

    # Lệnh khẩn của phụ huynh thắng mọi thứ và không có ân hạn: đề F4.2 đòi có hiệu lực trong 5 giây.
    if parent_locked:
        return Decision("block", "device", "Bố mẹ đã khóa máy. Máy mở lại khi bố mẹ mở khóa.", remaining, cause="parent")
    if paused_until is not None and now < paused_until:
        return _paused(policy, now, paused_until, app, allowed_apps, remaining)

    # Hết quota được xét trước khung giờ khóa, giống web: lý do "hết giờ" nói rõ hơn "đang giờ ngủ".
    left = quota - used_minutes
    if left <= 0 and quota_free:
        pass  # hết quota chung nhưng đang dùng nhóm không tính vào quota (vd học tập): vẫn dùng được, xét tiếp giờ khóa và quy tắc nhóm
    elif left <= 0:
        # Ân hạn tính bằng thời gian dùng máy thật sau khi hết quota: 60 giây lưu bài, sau đó mới khóa.
        # Ngày quota 0 thì không có gì để lưu: khóa luôn.
        grace = GRACE_SECONDS + left * 60
        if quota > 0 and grace > 0:
            return Decision("remind", None, f"Đã hết giờ hôm nay. Lưu bài nhé, máy khóa sau {math.ceil(grace)} giây.", 0, 0, cause="quota")
        return Decision("block", "device", "Bạn đã dùng hết giờ hôm nay.", 0, cause="quota")
    locked = next((s for s in policy["schedules"] if s["kind"] == "lock" and _is_active(s, now)), None)
    if locked is not None:
        grace = _lock_grace_left(locked, now)
        if grace is not None:
            return Decision("remind", None, f"{locked['name']} bắt đầu. Lưu bài nhé, máy khóa sau {math.ceil(grace)} giây.", remaining, 0, cause="schedule")
        return Decision("block", "device", f"{locked['name']}: máy khóa từ {locked['from']} đến {locked['to']}.", remaining, cause="schedule")

    if app is not None and app not in allowed_apps:
        reason = _app_block(policy, app, now, used_by_app)
        if reason is not None:
            return Decision("block", "app", reason, remaining, cause="app")

    # Cảnh báo theo mốc 10, 5, 1 phút cho cả hai thứ sắp tới: hết quota và giờ khóa. Cái nào gấp hơn thì nói cái đó.
    reminder = policy["reminderMinutes"]
    warnings = []
    upcoming = upcoming_lock(policy, now)
    if upcoming is not None:
        until = (_minutes(upcoming["from"]) * 60 - _seconds_of_day(now)) / 60
        mark = _milestone(until, reminder)
        if mark is not None:
            warnings.append((until, mark, f"Sắp tới giờ khóa máy: {upcoming['name']} lúc {upcoming['from']}.", "schedule"))
    mark = None if quota_free else _milestone(left, reminder)
    if mark is not None:
        warnings.append((left, mark, f"Còn {remaining} phút là hết giờ hôm nay.", "quota"))
    budget = policy.get("groupBudgets", {}).get(group) if group is not None and app not in allowed_apps else None
    if budget is not None:
        group_left = budget - group_minutes(policy, group, used_by_app)
        mark = _milestone(group_left, reminder)
        if mark is not None:
            warnings.append((group_left, mark, f"Còn {max(0, math.ceil(group_left))} phút cho nhóm {group} hôm nay.", "group"))
    if warnings:
        _, mark, reason, cause = min(warnings)
        return Decision("remind", None, reason, remaining, mark, cause=cause)
    return Decision("allow", None, "", remaining)
