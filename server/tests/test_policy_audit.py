"""Nhật ký kiểm toán phải ghi giá trị cũ → mới cho mọi thay đổi chính sách (đề F4.4)."""

from __future__ import annotations

from .helpers import enroll, full_policy, register


def _saved(client, first: dict, second: dict) -> dict[str, list[str]]:
    """Lưu chính sách `first`, rồi `second`; trả các dòng nhật ký mà lần lưu thứ hai tạo ra, gom theo hành động."""
    fam = enroll(client, register(client))
    url = f"/policy/{fam.child_id}"
    assert fam.put(url, first).status_code == 200
    before = {e["id"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 100}).json()["items"]}
    assert fam.put(url, second).status_code == 200
    rows: dict[str, list[str]] = {}
    for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 100}).json()["items"]:
        if e["id"] not in before and e["action"].startswith("Đổi"):  # bỏ dòng "Xem nhật ký" do chính lần đọc này ghi
            rows.setdefault(e["action"], []).append(e["detail"])
    return rows


def test_quota_mode_and_each_changed_day_show_old_and_new(client):
    rows = _saved(client, full_policy(), full_policy(quotaMode="same", dailyQuota={d: 120 for d in ("T2", "T3", "T4", "T5", "T6", "T7", "CN")}))
    details = rows["Đổi quota"]
    assert "Chế độ: Theo từng ngày → Chung mọi ngày" in details
    assert "T2: 4 giờ → 2 giờ" in details and "T7: 5 giờ → 2 giờ" in details


def test_app_rule_changes_show_old_and_new_and_adds_and_removals(client):
    new_apps = [
        {"id": "app-game-a", "name": "Trò chơi A", "group": "Trò chơi", "rule": "block"},  # giới hạn 1 giờ -> chặn
        {"id": "app-video", "name": "Video", "group": "Giải trí", "rule": "allow"},  # thêm mới; app-learn bị bỏ
    ]
    rows = _saved(client, full_policy(), full_policy(apps=new_apps, notifyNewApps=False))
    (detail,) = rows["Đổi quy tắc ứng dụng"]
    assert "Trò chơi A: quy tắc Giới hạn 1 giờ → Chặn" in detail
    assert "Thêm Video: Cho phép" in detail
    assert "Bỏ Học trực tuyến" in detail
    assert "Báo ứng dụng mới: Bật → Tắt" in detail


def test_schedule_and_reminder_changes_show_old_and_new(client):
    later = [{"id": "sch-sleep", "name": "Giờ ngủ", "kind": "lock", "from": "22:00", "to": "07:00", "days": ["T2", "T3", "T4", "T5", "CN"]}]
    rows = _saved(client, full_policy(), full_policy(schedules=later, reminderMinutes=15))
    (detail,) = rows["Đổi lịch tuần"]
    assert "Giờ ngủ: Khóa máy 21:00–07:00 (T2, T3, T4, T5, CN) → Khóa máy 22:00–07:00 (T2, T3, T4, T5, CN)" in detail
    assert "Nhắc trước: 10 phút → 15 phút" in detail


def test_domain_changes_list_what_was_added_and_removed(client):
    rows = _saved(client, full_policy(), full_policy(domainMode="allowlist", domains=["hoc.example", "doc.example"]))
    (detail,) = rows["Đổi danh sách tên miền"]
    assert "Chế độ: Chặn các tên miền trong danh sách → Chỉ cho phép các tên miền trong danh sách" in detail
    assert "Thêm: hoc.example, doc.example" in detail and "Bỏ: game-online.example" in detail


def test_a_change_that_cannot_be_described_is_still_logged_without_details(client):
    first = full_policy(domains=["a.example", "b.example"])
    rows = _saved(client, first, full_policy(domains=["b.example", "a.example"]))  # chỉ đổi thứ tự
    assert rows["Đổi danh sách tên miền"] == ["—"]


def test_unchanged_groups_write_nothing_and_long_details_are_clipped(client):
    domains = [f"ten-mien-rat-dai-so-{i}.example" for i in range(40)]
    rows = _saved(client, full_policy(), full_policy(domains=domains))
    assert set(rows) == {"Đổi danh sách tên miền"}  # quota, lịch, ứng dụng không đổi nên không có dòng
    (detail,) = rows["Đổi danh sách tên miền"]
    assert len(detail) == 500 and detail.endswith("…")
