"""Chính sách của một trẻ: giá trị mặc định, quota hôm nay, và ghi nhật ký khi phụ huynh đổi."""

from __future__ import annotations

import copy
from datetime import date

from sqlalchemy.orm import Session

from .. import audit, categories
from ..clock import DAY_KEYS, Clock
from ..models import Child, Policy


def default_policy() -> dict:
    """Chính sách của trẻ mới thêm: quota 2 giờ mỗi ngày, chưa có khung giờ, ứng dụng hay tên miền riêng nào,
    và nhóm tên miền theo mặc định cho trẻ 6–11 tuổi (đề F2.4)."""
    return {
        "quotaMode": "same",
        "dailyQuota": {day: 120 for day in DAY_KEYS},
        "reminderMinutes": 10,
        "schedules": [],
        "apps": [],
        "domainMode": "blocklist",
        "domains": [],
        "categoryRules": dict(categories.DEFAULT_RULES),
        "allowDomains": [],
        "notifyNewApps": True,
        "groupBudgets": {},
        "quotaFreeGroups": [],
        "blockedPaths": [],
    }


def ensure(db: Session, child: Child) -> Policy:
    policy = db.get(Policy, child.id)
    if policy is None:
        policy = Policy(child_id=child.id, data=default_policy(), version=1, bonus_minutes=0)
        db.add(policy)
        db.flush()
    elif "categoryRules" not in policy.data:
        # Chính sách lưu từ trước khi có nhóm tên miền: thêm nhóm "cho phép hết", không đổi luật đang áp dụng (nên không tăng số bản).
        policy.data = {**policy.data, "categoryRules": dict(categories.ALL_ALLOW), "allowDomains": []}
    if "groupBudgets" not in policy.data:
        # Từ trước khi có ngân sách nhóm (F1.6): không ngân sách nào, mọi nhóm tính vào quota như cũ.
        policy.data = {**policy.data, "groupBudgets": {}, "quotaFreeGroups": []}
    if "blockedPaths" not in policy.data:
        policy.data = {**policy.data, "blockedPaths": []}  # từ trước khi có proxy HTTP: chưa chặn đường dẫn nào
    return policy


def minutes_toward_quota(policy: dict, used_by_app: dict[str, float]) -> float:
    """Số phút tính vào quota chung: bỏ các ứng dụng thuộc nhóm "không tính vào quota" (F1.6). Giống agent và web."""
    free = set(policy.get("quotaFreeGroups", ()))
    group_of = {a["id"]: a["group"] for a in policy.get("apps", ())}
    return sum(minutes for app, minutes in used_by_app.items() if group_of.get(app) not in free)


def open_site(data: dict, domain: str) -> dict:
    """Phụ huynh duyệt cho mở một trang. "Chặn danh sách": bỏ khỏi danh sách chặn, và nếu nhóm của nó đang bị chặn thì thêm vào
    ngoại lệ "luôn cho phép". "Chỉ cho phép": thêm vào danh sách được phép."""
    data = dict(data)
    if data["domainMode"] == "allowlist":
        if domain not in data["domains"]:
            data["domains"] = [*data["domains"], domain]
        return data
    data["domains"] = [d for d in data["domains"] if d != domain]
    category = categories.category_of(domain, categories.table())
    allowed = data.get("allowDomains", [])
    if data.get("categoryRules", {}).get(category) == "block" and domain not in allowed:
        data["allowDomains"] = [*allowed, domain]
    return data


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


def new_app(app_id: str) -> dict:
    """Ứng dụng lạ lần đầu xuất hiện: thêm vào như "Ứng dụng mới cài" để phụ huynh phân loại."""
    return {"id": app_id, "name": app_id, "group": "Chưa phân loại", "rule": "allow", "isNew": True}


def learn_app_hashes(data: dict, pairs: list[tuple[str, str]], keep: int) -> tuple[dict, list[str]]:
    """Gộp các mã băm agent vừa gặp vào chính sách (đề F2.1). Trả về chính sách mới và các ứng dụng vừa được thêm.

    Mã đã thuộc một ứng dụng thì bỏ qua (một tệp chỉ thuộc một ứng dụng). Mỗi ứng dụng giữ `keep` mã gần nhất."""
    apps = [dict(a) for a in data["apps"]]
    by_id = {a["id"]: a for a in apps}
    known = {h for a in apps for h in a.get("sha256", [])}
    added: list[str] = []
    for app_id, digest in pairs:
        if digest in known:
            continue
        entry = by_id.get(app_id)
        if entry is None:
            entry = by_id[app_id] = new_app(app_id)
            apps.append(entry)
            added.append(app_id)
        entry["sha256"] = [*entry.get("sha256", []), digest][-keep:]
        known.add(digest)
    return {**data, "apps": apps}, added


def keep_learned_hashes(old: dict, new: dict) -> dict:
    """Mã băm do máy chủ tự học, phụ huynh không sửa: giữ nguyên mã đang có cho từng ứng dụng, bỏ qua thứ web gửi lên
    (web có thể đang giữ bản cũ, lưu đè sẽ làm mất mã agent vừa gửi)."""
    learned = {a["id"]: a["sha256"] for a in old["apps"] if a.get("sha256")}
    apps = []
    for app in new["apps"]:
        app = {k: v for k, v in app.items() if k != "sha256"}
        if app["id"] in learned:
            app["sha256"] = learned[app["id"]]
        apps.append(app)
    return {**new, "apps": apps}


def replace_data(policy: Policy, data: dict) -> None:
    """Gán lại cả dict (không sửa tại chỗ) để SQLAlchemy nhận ra cột JSON đã đổi, và tăng số bản."""
    policy.data = copy.deepcopy(data)
    policy.version += 1


def audit_changes(db: Session, clock: Clock, child: Child, old: dict, new: dict) -> None:
    """Ghi nhật ký mọi thay đổi chính sách kèm giá trị cũ → mới (đề F4.4), để trẻ thấy bố mẹ đã đổi gì.

    Quota mỗi ngày một dòng; các nhóm còn lại mỗi nhóm một dòng gộp. Nhóm nào có khác biệt mà không diễn tả được
    (vd chỉ đổi thứ tự) thì vẫn ghi một dòng, chi tiết "—": không để lọt một thay đổi nào.
    """

    def row(action: str, detail: str) -> None:
        audit.record(db, clock, actor="parent", child_id=child.id, action=action, detail=_clip(detail))

    for detail in _quota_changes(old, new):
        row("Đổi quota", detail)
    groups = (
        ("Đổi lịch tuần", ("schedules", "reminderMinutes"), _schedule_changes),
        ("Đổi quy tắc ứng dụng", ("apps", "notifyNewApps"), _app_changes),
        ("Đổi danh sách tên miền", ("domainMode", "domains"), _domain_changes),
        ("Đổi nhóm tên miền", ("categoryRules", "allowDomains"), _category_changes),
        ("Đổi ngân sách nhóm ứng dụng", ("groupBudgets", "quotaFreeGroups"), _budget_changes),
        ("Đổi danh sách đường dẫn", ("blockedPaths",), _path_changes),
    )
    for action, keys, describe in groups:
        if any(old[k] != new[k] for k in keys):
            row(action, "; ".join(describe(old, new)) or "—")


_QUOTA_MODES = {"same": "Chung mọi ngày", "per-day": "Theo từng ngày"}
_DOMAIN_MODES = {"blocklist": "Chặn các tên miền trong danh sách", "allowlist": "Chỉ cho phép các tên miền trong danh sách"}
_SCHEDULE_KINDS = {"lock": "Khóa máy", "block-games": "Chặn trò chơi"}
MAX_DETAIL = 500


def _clip(text: str) -> str:
    return text if len(text) <= MAX_DETAIL else text[: MAX_DETAIL - 1] + "…"


def _on_off(value: bool) -> str:
    return "Bật" if value else "Tắt"


def _quota_changes(old: dict, new: dict) -> list[str]:
    rows = []
    if old["quotaMode"] != new["quotaMode"]:
        rows.append(f"Chế độ: {_QUOTA_MODES[old['quotaMode']]} → {_QUOTA_MODES[new['quotaMode']]}")
    rows += [
        f"{day}: {_duration(old['dailyQuota'][day])} → {_duration(new['dailyQuota'][day])}"
        for day in DAY_KEYS
        if old["dailyQuota"][day] != new["dailyQuota"][day]
    ]
    return rows


def _schedule_text(s: dict) -> str:
    return f"{_SCHEDULE_KINDS.get(s['kind'], s['kind'])} {s['from']}–{s['to']} ({', '.join(s['days'])})"


def _by_id(items: list[dict]) -> dict[str, dict]:
    return {item["id"]: item for item in items}


def _schedule_changes(old: dict, new: dict) -> list[str]:
    parts = []
    before, after = _by_id(old["schedules"]), _by_id(new["schedules"])
    for sid, s in after.items():
        if sid not in before:
            parts.append(f"Thêm {s['name']}: {_schedule_text(s)}")
        elif before[sid] != s:
            parts.append(f"{s['name']}: {_schedule_text(before[sid])} → {_schedule_text(s)}")
    parts += [f"Bỏ {s['name']}" for sid, s in before.items() if sid not in after]
    if old["reminderMinutes"] != new["reminderMinutes"]:
        parts.append(f"Nhắc trước: {_duration(old['reminderMinutes'])} → {_duration(new['reminderMinutes'])}")
    return parts


def _app_rule(app: dict) -> str:
    if app["rule"] == "limit":
        return f"Giới hạn {_duration(app.get('limitMinutes') or 0)}"
    return "Chặn" if app["rule"] == "block" else "Cho phép"


def _app_change(before: dict, after: dict, schedules: dict[str, dict]) -> str:
    def window(app: dict) -> str:
        sid = app.get("blockedBy")
        return schedules.get(sid, {}).get("name", sid) if sid else "không"

    fields = (
        ("quy tắc", _app_rule(before), _app_rule(after)),
        ("nhóm", before["group"], after["group"]),
        ("khung giờ chặn", window(before), window(after)),
    )
    return ", ".join(f"{label} {a} → {b}" for label, a, b in fields if a != b)


def _app_changes(old: dict, new: dict) -> list[str]:
    parts = []
    before, after = _by_id(old["apps"]), _by_id(new["apps"])
    schedules = _by_id(new["schedules"])
    for aid, app in after.items():
        if aid not in before:
            parts.append(f"Thêm {app['name']}: {_app_rule(app)}")
        elif diff := _app_change(before[aid], app, schedules):
            parts.append(f"{app['name']}: {diff}")
    parts += [f"Bỏ {app['name']}" for aid, app in before.items() if aid not in after]
    if old["notifyNewApps"] != new["notifyNewApps"]:
        parts.append(f"Báo ứng dụng mới: {_on_off(old['notifyNewApps'])} → {_on_off(new['notifyNewApps'])}")
    return parts


def _domain_changes(old: dict, new: dict) -> list[str]:
    parts = []
    if old["domainMode"] != new["domainMode"]:
        parts.append(f"Chế độ: {_DOMAIN_MODES[old['domainMode']]} → {_DOMAIN_MODES[new['domainMode']]}")
    added = [d for d in new["domains"] if d not in old["domains"]]
    removed = [d for d in old["domains"] if d not in new["domains"]]
    if added:
        parts.append("Thêm: " + ", ".join(added))
    if removed:
        parts.append("Bỏ: " + ", ".join(removed))
    return parts


CATEGORY_LABELS = {
    "giao_duc": "Giáo dục",
    "giai_tri": "Giải trí",
    "mang_xa_hoi": "Mạng xã hội",
    "tro_choi": "Trò chơi",
    "khong_phu_hop_lua_tuoi": "Không phù hợp lứa tuổi",
    "chua_phan_loai": "Chưa phân loại",
}
_CATEGORY_RULES = {"allow": "Cho phép", "block": "Chặn"}


def _category_changes(old: dict, new: dict) -> list[str]:
    parts = [
        f"{label}: {_CATEGORY_RULES[old['categoryRules'][key]]} → {_CATEGORY_RULES[new['categoryRules'][key]]}"
        for key, label in CATEGORY_LABELS.items()
        if old["categoryRules"][key] != new["categoryRules"][key]
    ]
    added = [d for d in new["allowDomains"] if d not in old["allowDomains"]]
    removed = [d for d in old["allowDomains"] if d not in new["allowDomains"]]
    if added:
        parts.append("Luôn cho phép thêm: " + ", ".join(added))
    if removed:
        parts.append("Bỏ khỏi luôn cho phép: " + ", ".join(removed))
    return parts


def _path_changes(old: dict, new: dict) -> list[str]:
    added = [p for p in new["blockedPaths"] if p not in old["blockedPaths"]]
    removed = [p for p in old["blockedPaths"] if p not in new["blockedPaths"]]
    return [*(["Thêm: " + ", ".join(added)] if added else []), *(["Bỏ: " + ", ".join(removed)] if removed else [])]


def _budget_changes(old: dict, new: dict) -> list[str]:
    parts = []
    for group in sorted(set(old["groupBudgets"]) | set(new["groupBudgets"])):
        before, after = old["groupBudgets"].get(group), new["groupBudgets"].get(group)
        if before != after:
            fmt = lambda m: "không giới hạn riêng" if m is None else _duration(m)  # noqa: E731
            parts.append(f"{group}: {fmt(before)} → {fmt(after)}")
    for group in new["quotaFreeGroups"]:
        if group not in old["quotaFreeGroups"]:
            parts.append(f"{group}: không tính vào quota")
    for group in old["quotaFreeGroups"]:
        if group not in new["quotaFreeGroups"]:
            parts.append(f"{group}: tính lại vào quota")
    return parts


def _duration(minutes: int) -> str:
    h, m = divmod(max(0, round(minutes)), 60)
    if h == 0:
        return f"{m} phút"
    return f"{h} giờ" if m == 0 else f"{h} giờ {m} phút"
