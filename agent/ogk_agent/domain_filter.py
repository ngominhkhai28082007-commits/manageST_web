"""Chặn tên miền ở DNS proxy (lát 5, đề F2.3): một tên miền trong danh sách bị chặn cùng mọi tên miền con của nó.
Ở chế độ "chặn danh sách" còn chặn theo nhóm (đề F2.4): nhóm của tên miền lấy từ bảng phân loại máy chủ gửi kèm chính sách.

Cùng thuật toán với web (`selectors.isSameOrSubdomain`) và máy chủ (`schemas.normalize_domain`), để dashboard, màn hình của trẻ
và agent không bao giờ hiểu khác nhau: khớp theo ranh giới nhãn, nên danh sách có `x.com` thì `www.x.com` bị chặn nhưng `box.com` không."""

from __future__ import annotations

import struct
from collections.abc import Callable, Collection, Mapping

from .dns_proxy import NXDOMAIN, Query, reply
from .doh import is_doh
from .http_proxy import path_blocked

#: Lớp IN (Internet): chỉ xét lớp này, các lớp khác (CHAOS...) cho qua.
CLASS_IN = 1
#: Truy vấn ngược (IP ra tên) và tên cục bộ không bao giờ chặn: chế độ "chỉ cho phép" mà chặn cả chúng thì máy lỗi vặt khắp nơi.
NEVER_BLOCK_SUFFIXES = ("in-addr.arpa", "ip6.arpa", "localhost", "local")
#: Thời gian Windows nhớ câu trả lời "không tồn tại" (RFC 2308: lấy từ trường minimum của SOA đi kèm). Ngắn để khi bố mẹ
#: cho mở trang, máy trẻ vào được ngay thay vì chờ tới 15 phút như khi không có SOA.
NEGATIVE_TTL = 30
UNCATEGORIZED = "chua_phan_loai"
#: Loại câu hỏi trình duyệt gửi khi mở một trang: A (IPv4), AAAA (IPv6), HTTPS (RFC 9460). Chỉ chúng được tính là "đã vào" (D6).
VISIT_TYPES = frozenset({1, 28, 65})


def normalize(name: str) -> str:
    return name.strip().lower().rstrip(".")


def is_same_or_subdomain(domain: str, entry: str) -> bool:
    """`domain` là chính `entry` hay tên miền con của nó? Khớp theo ranh giới nhãn: "notfacebook.com" không thuộc "facebook.com"."""
    return domain == entry or domain.endswith("." + entry)


def category_of(domain: str, table: Mapping[str, str]) -> str:
    """Nhóm của mục khớp dài nhất (chính nó, rồi bỏ dần nhãn bên trái), không khớp thì "chưa phân loại". Giống máy chủ và web."""
    labels = domain.split(".")
    for i in range(len(labels)):
        found = table.get(".".join(labels[i:]))
        if found:
            return found
    return UNCATEGORIZED


def _listed(domain: str, entries: Collection[str]) -> bool:
    return any(is_same_or_subdomain(domain, normalize(entry)) for entry in entries if normalize(entry))


def is_blocked(name: str, mode: str, entries: Collection[str], always_allow: Collection[str] = (), *,
               rules: Mapping[str, str] | None = None, table: Mapping[str, str] | None = None, exceptions: Collection[str] = ()) -> bool:
    """`mode` blocklist: chặn tên trong danh sách và tên miền con, rồi chặn theo nhóm (`rules`) trừ các ngoại lệ "luôn cho phép".
    allowlist: chặn mọi tên KHÔNG thuộc danh sách (nhóm không áp dụng)."""
    domain = normalize(name)
    if not domain or "." not in domain:
        return False  # chuỗi rỗng, tên một nhãn ("localhost", tên máy trong mạng nhà): không phải tên miền công khai
    if any(is_same_or_subdomain(domain, keep) for keep in (*NEVER_BLOCK_SUFFIXES, *always_allow)):
        return False
    if mode != "blocklist":
        return not _listed(domain, entries)
    if _listed(domain, entries):
        return True
    if not rules or _listed(domain, exceptions):
        return False
    return rules.get(category_of(domain, table or {})) == "block"


def _name(text: str) -> bytes:
    return b"".join(bytes([len(label)]) + label.encode("ascii") for label in text.split(".")) + b"\0"


def nxdomain(data: bytes, query: Query) -> bytes:
    """NXDOMAIN kèm SOA (phần authority) có minimum = NEGATIVE_TTL, để bộ đệm âm của Windows chỉ giữ 30 giây."""
    rdata = _name("blocked.gioxanh.invalid") + _name("admin.gioxanh.invalid") + struct.pack("!IIIII", 1, 60, 60, 60, NEGATIVE_TTL)
    soa = struct.pack("!HHHIH", 0xC00C, 6, CLASS_IN, NEGATIVE_TTL, len(rdata)) + rdata  # 0xC00C: trỏ về tên trong câu hỏi
    return reply(data, query, NXDOMAIN, authority=soa, ns_count=1)


class DomainFilter:
    """Bộ quyết định gắn vào DnsProxy. Đọc chính sách mới nhất mỗi lần hỏi (chính sách đổi là có hiệu lực ngay)."""

    def __init__(
        self,
        policy: Callable[[], Mapping | None],
        *,
        always_allow: Callable[[], Collection[str]] = lambda: (),
        enforcing: Callable[[], bool] = lambda: True,
        on_block: Callable[[str], None] = lambda name: None,
        on_visit: Callable[[str], None] = lambda name: None,
    ) -> None:
        self._policy = policy
        self._always_allow = always_allow
        self._enforcing = enforcing
        self._on_block = on_block
        self._on_visit = on_visit

    def reason_for(self, name: str, path: str | None = None) -> str | None:
        """Bộ quyết định cho proxy HTTP cục bộ (`http_proxy.py`): cùng chính sách với DNS, thêm quy tắc đường dẫn khi biết đường dẫn
        (trang http://). Trả lý do để hiện cho trẻ, hoặc None nếu cho qua. Chưa chạy --enforce thì chỉ ghi nhận, không chặn."""
        policy = self._policy()
        if not policy:
            return None
        if is_blocked(
            name, policy.get("domainMode", "blocklist"), policy.get("domains", ()), self._always_allow(),
            rules=policy.get("categoryRules"), table=policy.get("domainCategories"), exceptions=policy.get("allowDomains", ()),
        ):
            reason = "Bố mẹ đã chặn trang web này."
        elif path is not None and (rule := path_blocked(name, path, policy.get("blockedPaths", ()))):
            reason = f"Bố mẹ đã chặn phần {rule} của trang này."
        else:
            return None
        self._on_block(name)  # chỉ ghi tên miền, không bao giờ ghi đường dẫn
        return reason if self._enforcing() else None

    def __call__(self, query: Query, data: bytes) -> bytes | None:
        if query.qclass != CLASS_IN:
            return None
        policy = self._policy()
        if not policy:
            return None  # chưa có chính sách thì chưa chặn gì
        if is_doh(normalize(query.name)) and self._enforcing():
            # Điểm cuối DNS-over-HTTPS và tên canary của Firefox (F2.6): không phải trang trẻ mở nên không ghi "bị chặn".
            return nxdomain(data, query)
        blocked = is_blocked(
            query.name, policy.get("domainMode", "blocklist"), policy.get("domains", ()), self._always_allow(),
            rules=policy.get("categoryRules"), table=policy.get("domainCategories"), exceptions=policy.get("allowDomains", ()),
        )
        if blocked:
            self._on_block(query.name)
            if self._enforcing():
                return nxdomain(data, query)
            # Chưa chạy --enforce: chỉ ghi nhận "đáng lẽ chặn", vẫn cho qua (giống ứng dụng và khóa máy, để thử không làm hỏng mạng).
        if query.qtype in VISIT_TYPES:
            self._on_visit(query.name)  # trang mở được thật: tính thời gian (D6)
        return None
