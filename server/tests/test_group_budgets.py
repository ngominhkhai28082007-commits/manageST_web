"""Ngân sách theo nhóm ứng dụng (F3, đề F1.6): trò chơi có bộ đếm riêng, học tập không tính vào quota."""

from __future__ import annotations

from .helpers import enroll, event, full_policy, register


def test_a_new_child_has_no_group_budget_and_an_old_policy_gets_the_same(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    policy = fam.get(f"/policy/{fam.child_id}").json()
    assert policy["groupBudgets"] == {} and policy["quotaFreeGroups"] == []


def test_only_known_groups_and_sane_minutes_are_accepted(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    assert fam.put(f"/policy/{fam.child_id}", full_policy(groupBudgets={"Phim": 30})).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(groupBudgets={"Trò chơi": 2000})).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(quotaFreeGroups=["Học hành"])).status_code == 422


def test_changing_group_budgets_is_logged_with_old_and_new_value(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy())
    assert fam.put(f"/policy/{fam.child_id}", full_policy(groupBudgets={"Trò chơi": 45}, quotaFreeGroups=["Học tập"])).status_code == 200
    rows = {e["action"]: e["detail"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]}
    assert rows["Đổi ngân sách nhóm ứng dụng"] == "Trò chơi: không giới hạn riêng → 45 phút; Học tập: không tính vào quota"


def test_learning_minutes_do_not_eat_into_the_quota_on_the_dashboard(client) -> None:  # noqa: ANN001
    fam = enroll(client, register(client))
    fam.put(f"/policy/{fam.child_id}", full_policy(quotaFreeGroups=["Học tập"]))
    at = "2026-10-22T13:00:00Z"  # 20:00 giờ Việt Nam, hôm nay theo đồng hồ của test
    fam.dpost("/events", {"events": [event("e1", "app", "app-learn", 50, at), event("e2", "app", "app-game-a", 30, at)]})
    report = fam.get(f"/reports/{fam.child_id}").json()
    assert report["used"] == 80 and report["remaining"] == report["quota"] - 30  # chỉ 30 phút trò chơi tính vào quota
