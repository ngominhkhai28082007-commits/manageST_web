"""Kênh truyền tới máy chủ (đề F5.3): TLS 1.2 trở lên, và agent **ghim chứng chỉ**.

Lúc ghép nối, agent lưu một chứng chỉ "neo tin cậy": chính chứng chỉ của máy chủ (lấy lúc ghép nối, bố mẹ so dấu vân tay), hoặc
CA riêng của gia đình (`pair --ca`). Từ đó mọi kết nối, cả HTTPS lẫn kênh chuông WebSocket, chỉ tin đúng neo này, không tin kho CA
của Windows. Việc kiểm diễn ra ngay trong bắt tay TLS, **trước khi** gửi byte HTTP nào: máy chủ giả mạo (kể cả có chứng chỉ do một CA
công cộng cấp) không bao giờ nhận được token của máy.

Ghim CA thay vì ghim chứng chỉ máy chủ: máy chủ đổi chứng chỉ (gia hạn) mà vẫn do CA đó ký thì agent vẫn chạy, không phải ghép lại."""

from __future__ import annotations

import hashlib
import ipaddress
import socket
import ssl
from urllib.parse import urlsplit


class InsecureServer(ValueError):
    """Địa chỉ máy chủ không dùng HTTPS (chỉ cho phép http:// tới chính máy này, để phát triển)."""


def is_loopback(host: str | None) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host or "").is_loopback
    except ValueError:
        return False


def require_https(url: str) -> None:
    """Đề F5.3: dữ liệu của trẻ chỉ đi qua TLS. http:// chỉ được dùng tới máy chủ chạy ngay trên máy này (lúc phát triển, thử)."""
    parts = urlsplit(url)
    if parts.scheme == "https" or (parts.scheme == "http" and is_loopback(parts.hostname)):
        return
    raise InsecureServer("Máy chủ phải dùng HTTPS (địa chỉ bắt đầu bằng https://).")


def fingerprint(pem: str) -> str:
    """SHA-256 của chứng chỉ, viết như `openssl x509 -noout -fingerprint -sha256`: "4A:52:...". Bố mẹ so chuỗi này bằng mắt."""
    digest = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper()
    return ":".join(digest[i : i + 2] for i in range(0, len(digest), 2))


def fetch_certificate(url: str, timeout: float = 10.0) -> str:
    """Chứng chỉ máy chủ đang trình ra (chưa kiểm gì), để bố mẹ so dấu vân tay lúc ghép nối rồi ghim. Không gửi dữ liệu nào."""
    parts = urlsplit(url)
    host, port = parts.hostname or "", parts.port or 443
    probe = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    probe.check_hostname = False
    probe.verify_mode = ssl.CERT_NONE  # chỉ để đọc chứng chỉ; không dùng kết nối này cho việc gì khác
    probe.minimum_version = ssl.TLSVersion.TLSv1_2
    with socket.create_connection((host, port), timeout=timeout) as raw, probe.wrap_socket(raw, server_hostname=host) as tls:
        der = tls.getpeercert(binary_form=True)
    return ssl.DER_cert_to_PEM_cert(der)


def pinned_context(pem: str) -> ssl.SSLContext:
    """Bối cảnh TLS chỉ tin `pem` (chứng chỉ máy chủ hoặc CA gia đình), vẫn kiểm tên máy, tối thiểu TLS 1.2.
    PARTIAL_CHAIN: cho phép neo là chính chứng chỉ máy chủ (không phải CA gốc) khi máy chủ dùng chứng chỉ do CA công cộng cấp."""
    context = ssl.create_default_context(cadata=pem)
    context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def context_for(url: str, pem: str | None) -> ssl.SSLContext | None:
    """Bối cảnh cho một máy chủ: có neo thì chỉ tin neo; https mà chưa ghim (máy ghép nối trước E1) thì dùng kho CA của Windows;
    http (chỉ tới chính máy này) thì không có TLS."""
    if not url.startswith("https://"):
        return None
    if pem:
        return pinned_context(pem)
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context
