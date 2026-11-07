"""Đồng hồ và các phép tính ngày giờ theo múi giờ của gia đình.

Mọi thời điểm lưu trong cơ sở dữ liệu là UTC (không múi giờ ngầm). Chỉ khi cần biết "hôm nay là ngày nào",
"đang là thứ mấy", "mấy giờ rồi" thì mới đổi sang múi giờ của gia đình.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Callable
from zoneinfo import ZoneInfo

#: Thứ tự T2..CN, khớp với giao diện (DayKey).
DAY_KEYS = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Clock:
    """Đồng hồ có thể thay trong test: truyền một hàm trả về thời điểm UTC."""

    def __init__(self, tz_name: str, now_fn: Callable[[], datetime] = utcnow) -> None:
        self.tz = ZoneInfo(tz_name)
        self._now_fn = now_fn

    def now(self) -> datetime:
        """Thời điểm hiện tại, UTC, có múi giờ."""
        return self._now_fn()

    def db_now(self) -> datetime:
        """Thời điểm hiện tại dạng UTC không múi giờ: đúng định dạng lưu trong cơ sở dữ liệu."""
        return self.now().astimezone(timezone.utc).replace(tzinfo=None)

    def local(self, moment: datetime | None = None) -> datetime:
        moment = moment or self.now()
        if moment.tzinfo is None:  # SQLite trả datetime không múi giờ; ta luôn lưu UTC
            moment = moment.replace(tzinfo=timezone.utc)
        return moment.astimezone(self.tz)

    def today(self) -> date:
        return self.local().date()

    def local_date(self, moment: datetime) -> date:
        return self.local(moment).date()

    def day_key(self, moment: datetime | None = None) -> str:
        return DAY_KEYS[self.local(moment).weekday()]

    def minute_of_day(self, moment: datetime | None = None) -> int:
        local = self.local(moment)
        return local.hour * 60 + local.minute


def to_iso(moment: datetime | None) -> str | None:
    """Thời điểm UTC (đọc từ cơ sở dữ liệu) -> chuỗi ISO có chữ Z để trả cho giao diện."""
    if moment is None:
        return None
    return aware(moment).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def aware(moment: datetime) -> datetime:
    """Đảm bảo có múi giờ UTC (dữ liệu đọc từ SQLite không giữ múi giờ)."""
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def minutes_of(hhmm: str) -> int:
    h, _, m = hhmm.partition(":")
    return int(h) * 60 + int(m or 0)


def days_back(today: date, count: int) -> list[date]:
    """`count` ngày gần nhất tính cả hôm nay, cũ nhất trước."""
    return [today - timedelta(days=count - 1 - i) for i in range(count)]
