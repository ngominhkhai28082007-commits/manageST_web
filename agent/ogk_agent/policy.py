"""Bộ quyết định (Policy Enforcer): với chính sách hiện có, hôm nay đã dùng bao nhiêu và đang mở ứng dụng nào,
máy trẻ nên được dùng, được nhắc, hay bị chặn.

Hàm thuần: không đọc giờ máy, không chạm mạng hay đĩa, nên thử được từng tình huống.
Các quy tắc phản chiếu web (web/src/data/schedule.ts, selectors.ts) để dashboard và máy trẻ không bao giờ hiểu khác nhau."""

from __future__ import annotations

import math
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

DAY_KEYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
MINUTES_PER_DAY = 1440


@dataclass(frozen=True)
class Decision:
    state: Literal["allow", "remind", "block"]
    #: Chỉ có khi state == "block": khóa cả máy, hay chỉ chặn ứng dụng đang mở.
    scope: Literal["device", "app"] | None = None
    #: Câu giải thích để hiện cho trẻ ("lý do bị chặn" là một phần của Quy định 4).
    reason: str = ""
    #: Quota còn lại hôm nay, làm tròn LÊN để trẻ không bị báo "0 phút" khi còn vài giây.
    remaining_minutes: int = 0


def _minutes(hhmm: str) -> int:
    hour, _, minute = hhmm.partition(":")
    return int(hour) * 60 + int(minute or 0)


def _windows(schedule: Mapping) -> list[tuple[int, int]]:
    """Khung giờ trong ngày được chọn, tính bằng phút từ 00:00.
    Khung qua nửa đêm (21:00 -> 07:00) khóa cả buổi sáng sớm lẫn buổi tối của ngày đó, giống thanh "Hôm nay sẽ như thế này" trên web."""
    start, end = _minutes(schedule["from"]), _minutes(schedule["to"])
    return [(start, end)] if start < end else [(start, MINUTES_PER_DAY), (0, end)]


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
    return None


def quota_for(policy: Mapping, now: datetime, bonus_minutes: int = 0) -> int:
    """Quota của hôm nay (phút), đã cộng giờ thưởng. Dùng chung cho quyết định và cho màn hình của trẻ, để hai nơi không lệch nhau."""
    return policy["dailyQuota"][DAY_KEYS[now.weekday()]] + bonus_minutes


def upcoming_lock(policy: Mapping, now: datetime) -> Mapping | None:
    """Khung khóa máy gần nhất sẽ bắt đầu trong phần còn lại của hôm nay."""
    minute = now.hour * 60 + now.minute
    today = DAY_KEYS[now.weekday()]
    later = [s for s in policy["schedules"] if s["kind"] == "lock" and today in s["days"] and _minutes(s["from"]) > minute]
    return min(later, key=lambda s: _minutes(s["from"]), default=None)


def evaluate(
    policy: Mapping,
    *,
    now: datetime,
    used_minutes: float,
    used_by_app: Mapping[str, float],
    bonus_minutes: int,
    app: str | None,
    allowed_apps: Collection[str] = (),
) -> Decision:
    """`now` là giờ địa phương của gia đình (có múi giờ). `allowed_apps` là các ứng dụng phụ huynh vừa duyệt cho mở tạm."""
    quota = quota_for(policy, now, bonus_minutes)
    remaining = max(0, math.ceil(quota - used_minutes))

    # Hết quota được xét trước khung giờ khóa, giống web: lý do "hết giờ" nói rõ hơn "đang giờ ngủ".
    if quota - used_minutes <= 0:
        return Decision("block", "device", "Bạn đã dùng hết giờ hôm nay.", 0)
    locked = next((s for s in policy["schedules"] if s["kind"] == "lock" and _is_active(s, now)), None)
    if locked is not None:
        return Decision("block", "device", f"{locked['name']}: máy khóa từ {locked['from']} đến {locked['to']}.", remaining)

    if app is not None and app not in allowed_apps:
        reason = _app_block(policy, app, now, used_by_app)
        if reason is not None:
            return Decision("block", "app", reason, remaining)

    reminder = policy["reminderMinutes"]
    if reminder > 0:
        upcoming = upcoming_lock(policy, now)
        if upcoming is not None and _minutes(upcoming["from"]) - (now.hour * 60 + now.minute) <= reminder:
            return Decision("remind", None, f"Sắp tới giờ khóa máy: {upcoming['name']} lúc {upcoming['from']}.", remaining)
        if remaining <= reminder:
            return Decision("remind", None, f"Còn {remaining} phút là hết giờ hôm nay.", remaining)
    return Decision("allow", None, "", remaining)
