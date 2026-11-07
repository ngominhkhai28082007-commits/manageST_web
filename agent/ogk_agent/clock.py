"""Đồng hồ theo múi giờ của gia đình. Có thể thay trong test bằng một hàm trả về thời điểm UTC."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Callable
from zoneinfo import ZoneInfo


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(moment: datetime) -> str:
    """Định dạng thời điểm gửi lên máy chủ: UTC, có chữ Z."""
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Clock:
    def __init__(self, tz_name: str, now_fn: Callable[[], datetime] = utcnow) -> None:
        self.tz = ZoneInfo(tz_name)
        self._now_fn = now_fn

    def now(self) -> datetime:
        return self._now_fn()

    def local(self, moment: datetime | None = None) -> datetime:
        return (moment or self.now()).astimezone(self.tz)

    def today(self) -> date:
        return self.local().date()

    def local_date(self, moment: datetime) -> date:
        return self.local(moment).date()

    def stamp_for(self, day: date) -> datetime:
        """Thời điểm đóng dấu cho số phút của ngày `day`. Hôm nay thì là bây giờ. Ngày đã qua thì 23:59 của chính ngày đó,
        vì máy chủ gán số phút vào ngày của thời điểm ghi, nên gửi muộn sau nửa đêm không được làm "dịch" số phút sang hôm nay."""
        if day >= self.today():
            return self.now()
        return datetime.combine(day, time(23, 59), tzinfo=self.tz).astimezone(timezone.utc)

    def week_ago(self) -> date:
        return self.today() - timedelta(days=7)
