"""Đối phó DNS-over-HTTPS (đề F2.6). Trình duyệt bật DoH thì hỏi tên qua HTTPS tới máy DoH riêng, đi vòng qua DNS proxy.

Ba lớp, đều chỉ chạy khi chặn thật (`--enforce`):
1. DNS proxy trả NXDOMAIN cho tên của các điểm cuối DoH công khai: trình duyệt không tìm được máy DoH, tự quay về DNS của hệ thống.
2. Tên "canary" `use-application-dns.net`: Firefox hỏi tên này trước khi bật DoH mặc định; NXDOMAIN nghĩa là "mạng có bộ lọc", Firefox tắt DoH.
3. Chính sách trình duyệt (`service.py`, lúc `install-service --enforce`): Chrome, Edge, Brave đặt `DnsOverHttpsMode = off`, Firefox khóa
   `DNSOverHTTPS`. Trình duyệt hiện dòng "do tổ chức quản lý", nên trẻ thấy được, không có gì ẩn.

Giới hạn: DoH tới một địa chỉ IP gõ tay (không cần tên) không chặn được bằng DNS; cần tường lửa (D8) hoặc WFP."""

from __future__ import annotations

#: Điểm cuối DoH công khai phổ biến (khớp cả tên miền con, ví dụ `chrome.cloudflare-dns.com`). Gồm cả 5 tên của bộ dữ liệu kiểm thử
#: `docs/du-lieu-kiem-thu/doh-diem-cuoi.csv` (có test kiểm).
DOH_ENDPOINTS = (
    "dns.google", "dns.google.com", "cloudflare-dns.com", "one.one.one.one", "dns.quad9.net", "doh.opendns.com", "dns.nextdns.io",
    "doh.cleanbrowsing.org", "dns.adguard.com", "dns.adguard-dns.com", "doh.mullvad.net", "dns.controld.com", "freedns.controld.com",
    "doh.dns.sb", "dns.alidns.com", "doh.pub", "doh.360.cn", "dns.twnic.tw", "dns0.eu", "doh.libredns.gr",
)
#: Firefox: NXDOMAIN cho tên này thì không bật DoH mặc định (https://support.mozilla.org/kb/canary-domain-use-application-dnsnet).
CANARY = "use-application-dns.net"


def is_doh(name: str) -> bool:
    """Tên (đã chuẩn hóa: chữ thường, không dấu chấm cuối) là điểm cuối DoH, tên miền con của nó, hay tên canary."""
    return name == CANARY or any(name == entry or name.endswith("." + entry) for entry in DOH_ENDPOINTS)
