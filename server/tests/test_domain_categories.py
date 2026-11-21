"""Phân loại tên miền 6 nhóm và chính sách nhóm mặc định cho trẻ 6–11 tuổi (đề F2.4, D5)."""

from __future__ import annotations

import csv
from collections import Counter

import pytest

from ogk_server import categories
from ogk_server.models import Policy
from ogk_server.schemas import CATEGORIES
from ogk_server.services import policy as policy_service

from .helpers import enroll, full_policy, register

#: Cột mac_dinh_tre_6_11 của bảng -> quy tắc nhóm. Ngân sách theo nhóm (F1.6) chưa có, nên "có ngân sách" là cho phép.
DEFAULT_COLUMN = {"cho_phep": "allow", "cho_phep_co_ngan_sach": "allow", "cho_phep_bao_phu_huynh": "allow", "chan": "block"}


def test_the_submitted_table_has_at_least_200_entries_across_all_six_groups():
    table = categories.table()
    assert len(table) >= 200
    assert set(Counter(table.values())) == set(CATEGORIES)


def test_the_default_for_6_to_11_matches_the_tables_own_default_column():
    with categories.TABLE_FILE.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            assert DEFAULT_COLUMN[row["mac_dinh_tre_6_11"]] == categories.DEFAULT_RULES[row["nhom"]], row["ten_mien"]


@pytest.mark.parametrize(
    ("domain", "expected"),
    [
        ("facebook.com", "mang_xa_hoi"),
        ("www.facebook.com", "mang_xa_hoi"),  # tên miền con thuộc nhóm của tên miền mẹ
        ("notfacebook.com", "chua_phan_loai"),  # khớp theo ranh giới nhãn, không theo chuỗi con
        ("scholar.google.com", "giao_duc"),  # mục dài nhất thắng: google.com chỉ là "chưa phân loại"
        ("www.google.com", "chua_phan_loai"),
        ("kids.britannica.com", "giao_duc"),
        ("roblox.com", "tro_choi"),
        ("trang-moi-chua-ai-biet.vn", "chua_phan_loai"),  # không có trong bảng
    ],
)
def test_a_domain_takes_the_group_of_its_longest_matching_entry(domain, expected):
    assert categories.category_of(domain, categories.table()) == expected


def test_a_broken_table_is_refused_with_the_line_number(tmp_path):
    bad = tmp_path / "bang.csv"
    bad.write_text("stt,ten_mien,nhom,mac_dinh_tre_6_11,ghi_chu\n1,hoc.example,giao_duc,cho_phep,\n2,choi.example,phim_anh,cho_phep,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dòng 3: nhóm lạ"):
        categories.load(bad)
    bad.write_text("stt,ten_mien,nhom,mac_dinh_tre_6_11,ghi_chu\n1,hoc.example,giao_duc,cho_phep,\n2,HOC.example,giao_duc,cho_phep,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="dòng 3: hoc.example bị trùng"):
        categories.load(bad)


def family(client):
    return enroll(client, register(client))


def test_a_new_child_starts_with_the_6_to_11_default(client):
    fam = family(client)
    policy = fam.get(f"/policy/{fam.child_id}").json()
    assert policy["categoryRules"] == categories.DEFAULT_RULES
    assert policy["categoryRules"]["mang_xa_hoi"] == "block" and policy["categoryRules"]["khong_phu_hop_lua_tuoi"] == "block"
    assert policy["allowDomains"] == []


def test_a_policy_saved_before_groups_existed_blocks_nothing_new_and_keeps_its_version():
    old = Policy(child_id="chd_cu", data={k: v for k, v in full_policy().items() if k not in ("categoryRules", "allowDomains")}, version=7)

    class Db:
        def get(self, _model, _key):
            return old

    policy = policy_service.ensure(Db(), type("Child", (), {"id": "chd_cu"})())
    assert policy.data["categoryRules"] == categories.ALL_ALLOW and policy.data["allowDomains"] == []
    assert policy.version == 7


def test_the_agent_and_the_web_get_the_same_table(client):
    fam = family(client)
    assert fam.dget("/policy/agent").json()["domainCategories"] == categories.table()
    assert fam.get("/sync/parent").json()["domainCategories"] == categories.table()


def test_changing_a_group_is_logged_with_old_and_new_value(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    rules = {**categories.DEFAULT_RULES, "mang_xa_hoi": "allow", "tro_choi": "block"}
    assert fam.put(f"/policy/{fam.child_id}", full_policy(categoryRules=rules, allowDomains=["Zalo.me"])).status_code == 200
    rows = {e["action"]: e["detail"] for e in fam.get("/audit", params={"childId": fam.child_id, "pageSize": 50}).json()["items"]}
    assert rows["Đổi nhóm tên miền"] == "Mạng xã hội: Chặn → Cho phép; Trò chơi: Cho phép → Chặn; Luôn cho phép thêm: zalo.me"


def test_every_group_needs_a_rule(client):
    fam = family(client)
    missing = {k: v for k, v in categories.DEFAULT_RULES.items() if k != "tro_choi"}
    assert fam.put(f"/policy/{fam.child_id}", full_policy(categoryRules=missing)).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(categoryRules={**categories.DEFAULT_RULES, "phim": "block"})).status_code == 422
    assert fam.put(f"/policy/{fam.child_id}", full_policy(categoryRules={**categories.DEFAULT_RULES, "tro_choi": "limit"})).status_code == 422


def _approve_site(fam, domain: str) -> dict:
    req = fam.dpost("/requests", {"kind": "site", "domain": domain}).json()
    fam.post(f"/requests/{req['id']}/approve", {})
    command = next(c for c in fam.dget("/commands/pending").json() if c["kind"] == "open-site")
    fam.dpost(f"/commands/{command['id']}/ack", {"state": "applied"})
    return fam.get(f"/policy/{fam.child_id}").json()


def test_approving_a_site_in_a_blocked_group_makes_it_an_exception(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    policy = _approve_site(fam, "www.facebook.com")
    assert policy["allowDomains"] == ["www.facebook.com"]
    assert policy["categoryRules"]["mang_xa_hoi"] == "block"  # chỉ mở đúng trang được duyệt, không mở cả nhóm


def test_approving_a_site_in_an_allowed_group_adds_no_exception(client):
    fam = family(client)
    fam.put(f"/policy/{fam.child_id}", full_policy())
    policy = _approve_site(fam, "game-online.example")
    assert "game-online.example" not in policy["domains"] and policy["allowDomains"] == []
