"""Bộ đếm giờ dùng máy (Screen-time Counter): cộng dồn số giây theo ứng dụng và theo trang web, chỉ báo lên máy chủ những phút tròn."""

from __future__ import annotations

import uuid
from datetime import date

from .clock import Clock, iso
from .store import COUNTERS, LocalStore

#: Máy chủ chỉ nhận mỗi sự kiện tối đa 1440 phút.
MAX_EVENT_MINUTES = 1440


class UsageMeter:
    def __init__(self, store: LocalStore, clock: Clock) -> None:
        self._store = store
        self._clock = clock

    def record(self, app: str, seconds: float) -> None:
        self._store.add_usage(self._clock.today().isoformat(), app, seconds)

    def record_site(self, site: str, seconds: float) -> None:
        """Thời gian ước lượng trên một trang (D6). Không cộng vào quota: số giây này đã nằm trong số giây của trình duyệt."""
        self._store.add_site_usage(self._clock.today().isoformat(), site, seconds)

    def used_minutes(self) -> float:
        return sum(self.used_by_app_minutes().values())

    def used_by_app_minutes(self) -> dict[str, float]:
        """Phút đã dùng hôm nay theo ứng dụng, của TRẺ chứ không riêng máy này: cộng thêm phần các máy khác đã báo lên máy chủ.
        Không thế thì trẻ có hai máy sẽ được gấp đôi quota."""
        day = self._clock.today().isoformat()
        total = dict(self._store.usage_seconds(day))
        for app, seconds in self._store.usage_elsewhere(day).items():
            total[app] = total.get(app, 0) + seconds
        return {app: seconds / 60 for app, seconds in total.items()}

    def flush(self) -> int:
        """Đưa các phút tròn chưa báo vào hàng đợi gửi. Phần lẻ dưới một phút ở lại cho lần sau. Trả về số sự kiện mới."""
        created = 0
        for type_ in COUNTERS:
            for day, name, pending in self._store.unreported_rows(type_):
                minutes = min(int(pending // 60), MAX_EVENT_MINUTES)
                if minutes < 1:
                    continue
                stamp = self._clock.stamp_for(date.fromisoformat(day))
                self._store.report(day, name, minutes, iso(stamp), uuid.uuid4().hex, self._store.policy_version() or None, type_)
                created += 1
        self._store.prune(self._clock.week_ago().isoformat())
        return created
