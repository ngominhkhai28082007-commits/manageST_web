"""Chặn theo đường dẫn ở proxy HTTP cục bộ của agent (đề F2, điểm cộng): kiểm và chuẩn hóa quy tắc, ghi nhật ký, agent nhận được."""

from __future__ import annotations

from .helpers import enroll, full_policy, register


def family(client):  # noqa: ANN001, ANN201
    return enroll(client, register(client))


def test_rules_are_normalized_deduplicated_and_reach_the_agent(client):
    fam = family(client)
    r = fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=["https://www.YouTube.com/Shorts/?x=1", "www.youtube.com/Shorts"]))
    assert r.status_code == 200, r.text
    assert r.json()["blockedPaths"] == ["www.youtube.com/Shorts"]
    assert fam.dget("/policy/agent").json()["blockedPaths"] == ["www.youtube.com/Shorts"]


def test_a_rule_without_a_path_or_with_a_bad_domain_is_refused(client):
    fam = family(client)
    assert fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=["youtube.com/"])).status_code == 422
    # Toàn dấu gạch chéo cũng là không có đường dẫn: không được lưu thành "youtube.com" (giống web).
    assert fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=["youtube.com//"])).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=["khong hop le/abc"])).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=[f"a.example/{i}" for i in range(51)])).status_code == 422


def test_changing_the_rules_is_logged_for_the_child_and_old_policies_get_an_empty_list(client):
    fam = family(client)
    assert fam.get(f"/policy/{fam.child_id}").json()["blockedPaths"] == []
    fam.put(f"/policy/{fam.child_id}", full_policy(blockedPaths=["youtube.com/shorts"]))
    logged = [v for v in fam.dget("/transparency").json()["parentViews"] if v["action"] == "Đổi danh sách đường dẫn"]
    assert logged and logged[0]["detail"] == "Thêm: youtube.com/shorts"
