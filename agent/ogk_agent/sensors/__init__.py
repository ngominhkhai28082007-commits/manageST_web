"""Cảm biến: nhìn xem trẻ đang dùng máy thế nào. Chỉ lấy TÊN ứng dụng (tên file chương trình) và thời gian rảnh tay.

Không lấy tiêu đề cửa sổ, nội dung hay địa chỉ trang, vì những thứ đó có thể chứa chuyện riêng tư và không nằm trong danh sách
dữ liệu đã công bố với trẻ (Quy định 4)."""

from __future__ import annotations

import ntpath
from dataclasses import dataclass
from typing import Protocol

#: Tên dùng khi đang dùng máy nhưng không đọc được tên ứng dụng (cửa sổ của quản trị viên, màn hình bảo mật...).
#: Vẫn phải tính giờ, nếu không trẻ chỉ cần mở một ứng dụng "lạ" là thoát được quota.
UNKNOWN_APP = "không rõ"
#: Chương trình của màn hình khóa và màn hình đăng nhập Windows: thấy chúng ở trước nhất nghĩa là máy đang khóa.
LOCK_SCREEN_APPS = frozenset({"lockapp", "logonui"})


@dataclass(frozen=True)
class Sample:
    #: Tên ứng dụng ở cửa sổ trước nhất; None nếu không đọc được.
    app: str | None
    #: Đã bao nhiêu giây không đụng chuột hay bàn phím.
    idle_seconds: float
    #: Máy đang khóa (Win+L, màn hình đăng nhập): đề F1.3 bắt không tính giờ lúc này.
    locked: bool = False
    #: Đường dẫn tệp chương trình, chỉ để băm SHA-256 (đề F2.1). Ở lại trong bộ nhớ, không lưu và không gửi đi.
    path: str | None = None
    #: Mã tiến trình của cửa sổ trước nhất: để agent kiểm mẫu Tray gửi có khớp một tiến trình đang chạy thật không.
    pid: int | None = None


class Sensor(Protocol):
    def sample(self) -> Sample: ...


def app_name(path: str) -> str:
    r"""C:\Program Files\Google\Chrome\chrome.exe -> "chrome". Viết thường để "Chrome.exe" và "chrome.exe" là một ứng dụng."""
    stem, _ = ntpath.splitext(ntpath.basename(path))
    return stem.lower()
