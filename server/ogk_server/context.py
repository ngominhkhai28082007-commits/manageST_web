"""Những thứ dùng chung cho cả ứng dụng: cấu hình, đồng hồ, nhà máy tạo phiên làm việc, bộ đẩy lệnh qua WebSocket."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from .clock import Clock
from .config import Settings
from .ratelimit import SlidingWindow
from .ws import ConnectionManager


@dataclass
class AppContext:
    settings: Settings
    clock: Clock
    session_factory: sessionmaker[Session]
    ws: ConnectionManager
    #: Đếm lần đăng nhập sai theo tên đăng nhập, để chặn đoán mật khẩu.
    login_failures: SlidingWindow
    #: Đếm lần nhập mã ghép nối theo địa chỉ IP, để chặn đoán mã ghép nối.
    claim_attempts: SlidingWindow
