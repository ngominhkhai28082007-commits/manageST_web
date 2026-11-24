"""Phân loại tên miền theo 6 nhóm (đề F2.4) và chính sách nhóm mặc định cho trẻ 6–11 tuổi.

Bảng gốc là `docs/du-lieu-kiem-thu/phan-loai-ten-mien.csv` (nộp kèm): máy chủ đọc thẳng tệp đó, gửi cho web (đồng bộ) và cho
agent (trong chính sách có chữ ký), nên cả ba cùng một bảng. Một tên miền thuộc nhóm của mục khớp dài nhất (theo ranh giới
nhãn): `scholar.google.com` là giáo dục dù `google.com` chưa phân loại. Không khớp mục nào thì là "chưa phân loại"."""

from __future__ import annotations

import csv
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path

from .schemas import CATEGORIES, validate_domain

UNCATEGORIZED = "chua_phan_loai"
TABLE_FILE = Path(__file__).resolve().parents[2] / "docs" / "du-lieu-kiem-thu" / "phan-loai-ten-mien.csv"

#: Mặc định cho trẻ 6–11 tuổi (cột mac_dinh_tre_6_11 của bảng): chặn mạng xã hội và nội dung không phù hợp lứa tuổi.
#: Giải trí và trò chơi được dùng, tính vào quota chung (ngân sách riêng theo nhóm là F1.6, làm sau).
DEFAULT_RULES = {
    "giao_duc": "allow",
    "giai_tri": "allow",
    "mang_xa_hoi": "block",
    "tro_choi": "allow",
    "khong_phu_hop_lua_tuoi": "block",
    "chua_phan_loai": "allow",
}
#: Chính sách có từ trước khi có nhóm: không chặn thêm gì, để gia đình đang dùng không bị đổi luật bất ngờ.
ALL_ALLOW = dict.fromkeys(CATEGORIES, "allow")


def load(path: Path) -> dict[str, str]:
    """Đọc bảng: tên miền -> nhóm. Dòng sai (tên miền hỏng, nhóm lạ, trùng) thì báo lỗi kèm số dòng, không bỏ qua lặng lẽ."""
    table: dict[str, str] = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            try:
                domain = validate_domain(row["ten_mien"])
            except ValueError as exc:
                raise ValueError(f"{path.name} dòng {line}: {exc}") from None
            category = row["nhom"].strip()
            if category not in CATEGORIES:
                raise ValueError(f"{path.name} dòng {line}: nhóm lạ “{category}”.")
            if domain in table:
                raise ValueError(f"{path.name} dòng {line}: {domain} bị trùng.")
            table[domain] = category
    return table


@lru_cache(maxsize=1)
def table() -> dict[str, str]:
    return load(TABLE_FILE)


def category_of(domain: str, entries: Mapping[str, str]) -> str:
    """Nhóm của `domain`: mục khớp dài nhất (chính nó, rồi bỏ dần nhãn bên trái). Cùng thuật toán với agent và web."""
    labels = domain.split(".")
    for i in range(len(labels)):
        found = entries.get(".".join(labels[i:]))
        if found:
            return found
    return UNCATEGORIZED
