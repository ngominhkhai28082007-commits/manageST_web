"""Báo cáo cho một trẻ. MỘT hàm duy nhất phục vụ cả dashboard phụ huynh lẫn Màn hình minh bạch của trẻ,
nên trẻ luôn thấy đúng những gì phụ huynh thấy (Quy định 4, ngay trong mã nguồn)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import audit
from ..clock import DAY_KEYS, days_back, to_iso
from ..context import AppContext
from ..models import AuditEntry, Child, Policy, Request, UsageEvent
from ..event_types import APP_USAGE, BLOCK_TYPES, DOMAIN_USAGE
from . import devices as device_service
from . import policy as policy_service

REPORT_GROUPS = ("Trò chơi", "Học tập", "Giải trí", "Khác")


def report_group(group: str | None) -> str:
    """Biểu đồ chỉ chia bốn nhóm cho dễ đọc; các nhóm còn lại gộp vào "Khác"."""
    return group if group in ("Trò chơi", "Học tập", "Giải trí") else "Khác"


#: Đề (F3.2): top 10 ứng dụng và top 10 tên miền.
TOP_LIMIT = 10


def _top(totals: dict[str, int], names: dict[str, str], limit: int) -> list[dict]:
    grand = sum(totals.values())
    rows = [
        {"name": names.get(key, key), "key": key, "minutes": minutes, "share": (minutes / grand if grand else 0.0)}
        for key, minutes in totals.items()
        if minutes > 0
    ]
    rows.sort(key=lambda r: (-r["minutes"], r["name"]))
    return rows[:limit]


def blocked_by_day(db: Session, child_id: str, since: date) -> dict[date, int]:
    """Số lần bị chặn mỗi ngày: mỗi sự kiện blocked_app hay locked là một lần."""
    rows = db.execute(
        select(UsageEvent.local_date, func.count())
        .where(UsageEvent.child_id == child_id, UsageEvent.type.in_(BLOCK_TYPES), UsageEvent.local_date >= since)
        .group_by(UsageEvent.local_date)
    ).all()
    return {day: int(count) for day, count in rows}


def build_dashboard(db: Session, ctx: AppContext, child: Child) -> dict:
    clock = ctx.clock
    today = clock.today()
    policy = policy_service.ensure(db, child)
    apps = {a["id"]: a for a in policy.data["apps"]}
    names = {app_id: a["name"] for app_id, a in apps.items()}

    window = days_back(today, 30)
    rows = db.execute(
        select(UsageEvent.local_date, UsageEvent.type, UsageEvent.subject, func.sum(UsageEvent.duration_sec))
        .where(UsageEvent.child_id == child.id, UsageEvent.local_date >= window[0], UsageEvent.type.in_((APP_USAGE, DOMAIN_USAGE)))
        .group_by(UsageEvent.local_date, UsageEvent.type, UsageEvent.subject)
    ).all()

    by_app: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    by_domain: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for local_date, kind, name, seconds in rows:
        (by_app if kind == APP_USAGE else by_domain)[local_date][name] += int(seconds) // 60
    blocked = blocked_by_day(db, child.id, window[0])

    def day_usage(day: date, label: str) -> dict:
        groups = dict.fromkeys(REPORT_GROUPS, 0)
        for app_id, minutes in by_app.get(day, {}).items():
            groups[report_group(apps.get(app_id, {}).get("group"))] += minutes
        return {
            "date": day.isoformat(),
            "label": label,
            "minutes": sum(groups.values()),
            "byGroup": groups,
            "quota": policy_service.quota_on(policy, day),
        }

    def series(count: int) -> list[dict]:
        out = []
        for day in days_back(today, count):
            if day == today:
                label = "Hôm nay"
            elif count == 7:
                label = DAY_KEYS[day.weekday()]
            else:
                label = f"{day.day:02d}/{day.month:02d}"
            out.append(day_usage(day, label))
        return out

    def top_over(count: int, source: dict[date, dict[str, int]], limit: int, translate: bool) -> list[dict]:
        totals: dict[str, int] = defaultdict(int)
        for day in days_back(today, count):
            for key, minutes in source.get(day, {}).items():
                totals[key] += minutes
        rows_ = _top(totals, names if translate else {}, limit)
        return (
            [{"appId": r["key"], "name": r["name"], "minutes": r["minutes"], "share": r["share"]} for r in rows_]
            if translate
            else [{"domain": r["name"], "minutes": r["minutes"]} for r in rows_]
        )

    used = sum(by_app.get(today, {}).values())
    counted = policy_service.minutes_toward_quota(policy.data, by_app.get(today, {}))
    quota = policy_service.quota_on(policy, today)
    # Lần đồng bộ gần nhất của bất kỳ máy nào của trẻ, không chỉ máy đầu tiên.
    last_sync = max((d.last_seen for d in device_service.active_devices(db, child.id) if d.last_seen is not None), default=None)

    requests = list(
        db.scalars(
            select(Request)
            .where(Request.child_id == child.id, Request.kind != "revoke")
            .order_by(Request.created_at.desc(), Request.id.desc())
            .limit(50)
        )
    )
    # Những lần phụ huynh xem hoặc thay đổi dữ liệu của trẻ. Trẻ xem được danh sách này.
    parent_views = list(
        db.scalars(
            select(AuditEntry)
            .where(AuditEntry.child_id == child.id, AuditEntry.actor == "parent")
            .order_by(AuditEntry.id.desc())
            .limit(100)
        )
    )
    # Các lần giờ máy bị đổi: phụ huynh thấy trong nhật ký, nên trẻ cũng phải thấy (Quy định 4).
    clock_changes = list(
        db.scalars(
            select(AuditEntry)
            .where(AuditEntry.child_id == child.id, AuditEntry.action == audit.CLOCK_CHANGED)
            .order_by(AuditEntry.id.desc())
            .limit(20)
        )
    )

    return {
        "used": used,
        "quota": quota,
        "remaining": max(0, quota - counted),
        "topApps": top_over(1, by_app, TOP_LIMIT, True),
        "topDomains": top_over(1, by_domain, TOP_LIMIT, False),
        "topApps7d": top_over(7, by_app, TOP_LIMIT, True),
        "topDomains7d": top_over(7, by_domain, TOP_LIMIT, False),
        "topApps30d": top_over(30, by_app, TOP_LIMIT, True),
        "topDomains30d": top_over(30, by_domain, TOP_LIMIT, False),
        "last7": series(7),
        "last30": series(30),
        "requests": [_request(r) for r in requests],
        "parentViews": [
            {"id": e.id, "at": to_iso(e.at), "action": e.action, "detail": e.detail} for e in parent_views
        ],
        # Số lần bị chặn (đề F3.2): mở ứng dụng bị chặn và máy bị khóa. Cùng hàm cho phụ huynh và trẻ.
        "blockedToday": blocked.get(today, 0),
        "blocked7d": sum(blocked.get(d, 0) for d in days_back(today, 7)),
        "blocked30d": sum(blocked.get(d, 0) for d in window),
        "clockChanges": [{"id": e.id, "at": to_iso(e.at), "detail": e.detail} for e in clock_changes],
        "lastSyncAt": to_iso(last_sync),
    }


def _request(r: Request) -> dict:
    return {
        "id": r.id,
        "kind": r.kind,
        "createdAt": to_iso(r.created_at),
        "minutes": r.minutes,
        "appId": r.app_id,
        "domain": r.domain,
        "reason": r.reason,
        "status": r.status,
        "decidedAt": to_iso(r.decided_at),
        "grantedMinutes": r.granted_minutes,
        "parentMessage": r.parent_message,
    }


def period_comparison(db: Session, ctx: AppContext, child: Child, days: int) -> dict:
    """Tổng số phút dùng trong `days` ngày gần nhất và trong `days` ngày liền trước đó (để so "ít hơn tuần trước")."""
    today = ctx.clock.today()
    start_prev = today - timedelta(days=2 * days - 1)

    def total(since: date, until: date) -> int:
        value = db.scalar(
            select(func.coalesce(func.sum(UsageEvent.duration_sec), 0) / 60).where(
                UsageEvent.child_id == child.id, UsageEvent.type == APP_USAGE, UsageEvent.local_date >= since, UsageEvent.local_date <= until
            )
        )
        return int(value or 0)

    current_start = today - timedelta(days=days - 1)
    return {"total": total(current_start, today), "previous": total(start_prev, current_start - timedelta(days=1))}


def policy_row(db: Session, child: Child) -> Policy:
    return policy_service.ensure(db, child)
