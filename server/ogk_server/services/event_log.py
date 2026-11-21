"""Hai loại sự kiện do máy chủ tự ghi (đề F3.1): trẻ xin vượt quy tắc (unlock_request) và phụ huynh cho phép, máy đã áp dụng
(override_granted). Cùng bảng, cùng lược đồ với sự kiện agent gửi, nên báo cáo và thời hạn lưu 90 ngày áp dụng như nhau."""

from __future__ import annotations

from sqlalchemy.orm import Session

from ..context import AppContext
from ..event_types import second_level
from ..models import Device, Policy, UsageEvent

#: subject khi trẻ xin thêm giờ hay phụ huynh cộng giờ: thứ bị vượt là quota, không phải một ứng dụng hay tên miền.
QUOTA = "quota"
#: subject khi phụ huynh mở khóa máy (bỏ lệnh "Khóa ngay").
DEVICE = "device"


def record(db: Session, ctx: AppContext, device: Device, *, type: str, subject: str, duration_sec: int, key: str) -> None:  # noqa: A002
    """`key` là id của yêu cầu hay lệnh: ghi lại cùng một việc hai lần (lệnh được báo "đã áp dụng" lại) không đếm trùng."""
    policy = db.get(Policy, device.child_id)
    db.add(
        UsageEvent(
            device_id=device.id,
            child_id=device.child_id,
            client_event_id=f"srv-{key}",
            ts=ctx.clock.db_now(),
            local_date=ctx.clock.today(),
            type=type,
            subject=subject,
            duration_sec=duration_sec,
            policy_id=policy.version if policy else None,
        )
    )


def subject_of(kind: str, app_id: str | None, domain: str | None) -> str:
    """Thứ bị xin vượt: quota (thêm giờ), mã ứng dụng, hay tên miền cấp hai."""
    if kind in ("time", "grant-time"):
        return QUOTA
    if kind in ("app", "open-app"):
        return app_id or QUOTA
    if kind in ("site", "open-site"):
        return second_level(domain) if domain else QUOTA
    return DEVICE
