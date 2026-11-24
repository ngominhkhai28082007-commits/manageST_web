"""Lược đồ sự kiện theo đề F3.1: ts, device_id, child_id, type, subject, duration_sec, policy_id.

`type` thuộc đúng 9 giá trị của đề. `subject` là mã ứng dụng hoặc tên miền cấp hai, không bao giờ là địa chỉ đầy đủ."""

from __future__ import annotations

#: Agent gửi lên. app_stop: hết một quãng dùng ứng dụng (duration_sec là độ dài quãng đó). domain_query: tên miền được hỏi qua DNS.
AGENT_TYPES = ("app_start", "app_stop", "domain_query", "blocked_app", "blocked_domain", "quota_warning", "locked")
#: Máy chủ tự ghi: trẻ xin mở khóa hay thêm giờ (unlock_request), phụ huynh cho phép vượt quy tắc và máy đã áp dụng (override_granted).
SERVER_TYPES = ("unlock_request", "override_granted")
EVENT_TYPES = AGENT_TYPES + SERVER_TYPES

#: Loại mang thời gian dùng: cộng vào số phút của ứng dụng và tên miền.
APP_USAGE, DOMAIN_USAGE = "app_stop", "domain_query"
#: Mỗi sự kiện loại này là một lần bị chặn (đề F3.2).
BLOCK_TYPES = ("blocked_app", "blocked_domain", "locked")
#: Loại mà subject là tên miền (rút về cấp hai).
DOMAIN_TYPES = ("domain_query", "blocked_domain")

#: Các đuôi hai tầng hay gặp: "hoc.edu.vn" là tên miền cấp hai của "www.hoc.edu.vn", không phải "edu.vn".
TWO_PART_SUFFIXES = frozenset({
    "edu.vn", "com.vn", "gov.vn", "org.vn", "net.vn", "ac.vn", "info.vn", "name.vn", "pro.vn", "biz.vn", "health.vn", "int.vn",
    "co.uk", "ac.uk", "gov.uk", "org.uk", "com.au", "edu.au", "co.jp", "ac.jp", "co.kr", "com.sg", "edu.sg", "com.cn", "edu.cn",
})


def second_level(domain: str) -> str:
    """"www.hoctructuyen.example" -> "hoctructuyen.example"; "lop5.hoc.edu.vn" -> "hoc.edu.vn". Tên miền đã chuẩn hóa (viết thường)."""
    labels = domain.split(".")
    keep = 3 if len(labels) >= 3 and ".".join(labels[-2:]) in TWO_PART_SUFFIXES else 2
    return ".".join(labels[-keep:])
