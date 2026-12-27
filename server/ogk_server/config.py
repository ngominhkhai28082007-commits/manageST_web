"""Cấu hình đọc từ biến môi trường (tiền tố OGK_). Mọi giá trị đều có mặc định an toàn để chạy thử trên máy cá nhân."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    return default if raw is None else raw.strip().lower() in {"1", "true", "yes", "on"}


#: Khóa thử có sẵn trong mã nguồn: ai đọc mã cũng biết, nên chỉ được dùng ở chế độ phát triển.
DEFAULT_SECRET_KEY = "dev-only-change-me-please-0123456789"


@dataclass(frozen=True)
class Settings:
    #: Đường dẫn file SQLite. ":memory:" dùng cho test.
    database_url: str = field(default_factory=lambda: os.environ.get("OGK_DATABASE_URL", "sqlite:///./ogk.db"))
    #: Khóa ký token đăng nhập của phụ huynh. PHẢI đặt giá trị riêng khi chạy thật.
    secret_key: str = field(default_factory=lambda: os.environ.get("OGK_SECRET_KEY", DEFAULT_SECRET_KEY))
    #: Múi giờ của gia đình: quyết định "hôm nay" là ngày nào, khung giờ ngủ tính theo giờ nào.
    timezone: str = field(default_factory=lambda: os.environ.get("OGK_TIMEZONE", "Asia/Ho_Chi_Minh"))
    #: Dữ liệu sử dụng được giữ bao nhiêu ngày rồi tự xóa.
    retention_days: int = field(default_factory=lambda: int(os.environ.get("OGK_RETENTION_DAYS", "90")))
    token_hours: int = field(default_factory=lambda: int(os.environ.get("OGK_TOKEN_HOURS", "12")))
    #: Khóa mã hóa trường nhạy cảm (đề F5.5), base64 của 32 byte. Không đặt thì dẫn xuất từ OGK_SECRET_KEY: khi đó đổi khóa bí mật
    #: là mất dữ liệu đã mã hóa, nên chạy thật hãy đặt riêng và giữ kỹ.
    data_key: str | None = field(default_factory=lambda: os.environ.get("OGK_DATA_KEY") or None)
    #: Hạn token truy cập của thiết bị (đề F5.4: 15 phút). Token làm mới sống tới khi thu hồi hoặc gỡ.
    device_access_minutes: int = field(default_factory=lambda: int(os.environ.get("OGK_DEVICE_ACCESS_MINUTES", "15")))
    pairing_minutes: int = field(default_factory=lambda: int(os.environ.get("OGK_PAIRING_MINUTES", "10")))
    pairing_max_attempts: int = field(default_factory=lambda: int(os.environ.get("OGK_PAIRING_MAX_ATTEMPTS", "5")))
    otp_minutes: int = field(default_factory=lambda: int(os.environ.get("OGK_OTP_MINUTES", "5")))
    #: Quá ngần này giây không có heartbeat thì máy được coi là ngoại tuyến (heartbeat 60 giây một lần).
    offline_after_seconds: int = field(default_factory=lambda: int(os.environ.get("OGK_OFFLINE_AFTER_SECONDS", "180")))
    #: Giới hạn tần suất: tối đa bao nhiêu yêu cầu mỗi phút cho mỗi địa chỉ IP. 0 là tắt.
    rate_limit_per_minute: int = field(default_factory=lambda: int(os.environ.get("OGK_RATE_LIMIT_PER_MINUTE", "300")))
    #: Chế độ phát triển: trả mã OTP trong phản hồi để thử mà không cần SMS thật, và cho đăng nhập Google giả lập. KHÔNG bật khi chạy thật.
    dev_mode: bool = field(default_factory=lambda: _bool("OGK_DEV_MODE", False))
    #: Cookie phiên có cờ Secure (chỉ gửi qua HTTPS). None: bật khi chạy thật, tắt ở chế độ phát triển (http://localhost).
    cookie_secure_setting: bool | None = field(
        default_factory=lambda: _bool("OGK_COOKIE_SECURE", False) if "OGK_COOKIE_SECURE" in os.environ else None
    )
    #: Có chạy tác vụ dọn dữ liệu cũ nền không (test tắt đi).
    run_background_jobs: bool = field(default_factory=lambda: _bool("OGK_BACKGROUND_JOBS", True))
    #: Nguồn gốc (origin) của dashboard được phép gọi API, cách nhau dấu phẩy.
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(o for o in os.environ.get("OGK_CORS_ORIGINS", "http://localhost:5173").split(",") if o)
    )

    @property
    def cookie_secure(self) -> bool:
        return (not self.dev_mode) if self.cookie_secure_setting is None else self.cookie_secure_setting

    def check_secret_key(self) -> None:
        """Chạy thật (không bật dev_mode) mà vẫn dùng khóa mặc định thì từ chối khởi động: ai cũng ký giả được token."""
        if not self.dev_mode and self.secret_key == DEFAULT_SECRET_KEY:
            raise RuntimeError(
                "OGK_SECRET_KEY chưa được đặt: đang dùng khóa mặc định ai cũng biết. "
                "Hãy đặt khóa riêng (chuỗi ngẫu nhiên dài), hoặc bật OGK_DEV_MODE=1 nếu chỉ chạy thử."
            )
