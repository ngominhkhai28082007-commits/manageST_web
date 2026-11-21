"""Cấu hình của agent. Các số mặc định theo Architecture.md (heartbeat 60 giây)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


#: Thư mục dữ liệu khi cài cho cả máy (lát 4): tạo bằng `setup-folder` trong cửa sổ quản trị, ACL chỉ SYSTEM và Administrators ghi.
SYSTEM_DATA_DIR = Path(os.environ.get("ProgramData") or r"C:\ProgramData") / "OGK-Agent"


def user_data_dir() -> Path:
    """Thư mục của từng người dùng: chỉ dùng khi chưa cài cho cả máy (chạy thử, phát triển). Trẻ đọc và ghi được."""
    base = os.environ.get("LOCALAPPDATA")
    return (Path(base) if base else Path.home() / ".local" / "share") / "OGK-Agent"


def system_install_exists() -> bool:
    """Đã cài cho cả máy chưa. Chỉ xem thư mục có tồn tại không (Users được phép), không đọc tệp nào bên trong."""
    try:
        return SYSTEM_DATA_DIR.is_dir()
    except OSError:
        return False


def default_data_dir() -> Path:
    """Đã cài cho cả máy thì dùng ProgramData, không thì thư mục của người dùng."""
    return SYSTEM_DATA_DIR if system_install_exists() else user_data_dir()


@dataclass(frozen=True)
class AgentConfig:
    data_dir: Path
    #: Múi giờ của gia đình: quyết định "hôm nay" là ngày nào và khung giờ ngủ tính theo giờ nào (khớp OGK_TIMEZONE của máy chủ).
    timezone: str = "Asia/Ho_Chi_Minh"
    heartbeat_seconds: float = 60.0
    #: Cứ chừng này giây nhìn một lần xem trẻ đang mở ứng dụng nào. Đề F1.2 đòi khóa trong 5 giây sau khi hết khung cho phép,
    #: nên chu kỳ phải ngắn hơn 5 giây (cộng thời gian ra quyết định). 3 giây vẫn rẻ: một lần lấy mẫu chưa tới 1 ms CPU.
    sample_seconds: float = 3.0
    #: Quá chừng này giây không đụng chuột hay bàn phím thì coi như trẻ đã rời máy, không tính giờ.
    idle_seconds: float = 300.0
    #: Đề mục 4.3, chính sách hết hạn: mất liên lạc với máy chủ quá chừng này ngày thì chỉ nhắc, không khóa (fail-open có báo).
    #: Lý do: máy chủ của gia đình hỏng không được làm trẻ mất máy để học; phụ huynh vẫn thấy máy "Ngoại tuyến" trên dashboard.
    policy_grace_days: float = 7.0
    #: Đề F5.9 và Quy định 4: biểu tượng khay không chạy thì agent tự dừng, không bao giờ theo dõi ngầm.
    #: Chỉ test mới tắt; cố ý KHÔNG có cờ dòng lệnh nào tắt được, vì một cờ như vậy chính là "chế độ chạy ẩn".
    require_tray: bool = True
    #: Máy DNS thượng nguồn của DNS proxy (lát 5). D3 sẽ lấy đúng máy DNS card mạng đang dùng trước khi trỏ về 127.0.0.1.
    dns_upstreams: tuple[str, ...] = ("8.8.8.8", "1.1.1.1")

    @property
    def db_path(self) -> Path:
        return self.data_dir / "agent.db"
