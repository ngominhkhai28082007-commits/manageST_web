"""Chính sách của một trẻ: giá trị mặc định, quota hôm nay, và ghi nhật ký khi phụ huynh đổi."""

from __future__ import annotations

import copy
from datetime import date

from sqlalchemy.orm import Session

from .. import audit
from ..clock import DAY_KEYS, Clock
from ..models import Child, Policy


def default_policy() -> dict:
    """Chính sách của trẻ mới thêm: quota 2 giờ mỗi ngày, chưa có khung giờ, ứng dụng hay tên miền nào."""
    return {
        "quotaMode": "same",
        "dailyQuota": {day: 120 for day in DAY_KEYS},
        "reminderMinutes": 10,
        "schedules": [],
        "apps": [],
        "domainMode": "blocklist",
        "domains": [],
        "notifyNewApps": True,
    }


def ensure(db: Session, child: Child) -> Policy:
    policy = db.get(Policy, child.id)
    if policy is None:
        policy = Policy(child_id=child.id, data=default_policy(), version=1, bonus_minutes=0)
        db.add(policy)
        db.flush()
    return policy


def base_quota(policy: Policy, day: date) -> int:
    return int(policy.data["dailyQuota"][DAY_KEYS[day.weekday()]])


def bonus_for(policy: Policy, day: date) -> int:
    """Số phút được cho thêm chỉ có hiệu lực đúng ngày được cấp. Sang ngày mới là hết."""
    return policy.bonus_minutes if policy.bonus_date == day else 0


def quota_on(policy: Policy, day: date) -> int:
    return base_quota(policy, day) + bonus_for(policy, day)


def add_bonus(policy: Policy, minutes: int, today: date) -> None:
    policy.bonus_minutes = bonus_for(policy, today) + minutes
    policy.bonus_date = today


def replace_data(policy: Policy, data: dict) -> None:
    """Gán lại cả dict (không sửa tại chỗ) để SQLAlchemy nhận ra cột JSON đã đổi, và tăng số bản."""
    policy.data = copy.deepcopy(data)
    policy.version += 1


def audit_changes(db: Session, clock: Clock, child: Child, old: dict, new: dict) -> None:
    """Mỗi thay đổi quan trọng một dòng nhật ký, giống bản thử trên giao diện, để trẻ thấy bố mẹ đã đổi gì."""
    for day in DAY_KEYS:
        if old["dailyQuota"][day] != new["dailyQuota"][day]:
            audit.record(
                db,
                clock,
                actor="parent",
                child_id=child.id,
                action="Đổi quota",
                detail=f"{day}: {_duration(old['dailyQuota'][day])} → {_duration(new['dailyQuota'][day])}",
            )
    checks = (
        ("Đổi lịch tuần", ("schedules", "reminderMinutes")),
        ("Đổi quy tắc ứng dụng", ("apps", "notifyNewApps")),
        ("Đổi danh sách tên miền", ("domainMode", "domains")),
    )
    for action, keys in checks:
        if any(old[k] != new[k] for k in keys):
            audit.record(db, clock, actor="parent", child_id=child.id, action=action, detail=child.name)


def _duration(minutes: int) -> str:
    h, m = divmod(max(0, round(minutes)), 60)
    if h == 0:
        return f"{m} phút"
    return f"{h} giờ" if m == 0 else f"{h} giờ {m} phút"
