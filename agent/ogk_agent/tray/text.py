"""Chữ và quy tắc hiển thị cho Tray UI. Thuần hàm, không đụng giao diện, nên thử được mà không cần mở cửa sổ."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

IconState = Literal["ok", "remind", "block", "offline"]

#: Số ngày dữ liệu được giữ trên máy chủ (theo đề), khớp RETENTION_DAYS của web.
RETENTION_DAYS = 90

#: Nội dung đồng thuận, nói với trẻ. Phản chiếu web/src/content/policy.ts (cùng nguồn với màn đồng thuận lúc ghép nối).
COLLECTED_FOR_CHILD = (
    "Thời gian bạn dùng máy",
    "Tên ứng dụng bạn đang mở",
    "Tên các trang web bạn vào và khoảng bao lâu (không có nội dung)",
    "Yêu cầu xin thêm giờ của bạn",
    "Những lần giờ trên máy bị chỉnh",
    "Số lần bạn bị chặn (mở ứng dụng bị chặn, máy bị khóa)",
)
NOT_COLLECTED_FOR_CHILD = ("Tin nhắn của bạn", "Phím bạn gõ", "Ảnh chụp màn hình", "Camera và micro", "Mật khẩu")

REQUEST_STATUS = {
    "pending": "Đang chờ bố mẹ trả lời",
    "approved": "Bố mẹ đã đồng ý",
    "rejected": "Bố mẹ không đồng ý",
    "cancelled": "Bạn đã hủy",
    "confirmed": "Bố mẹ đã xác nhận",
}
REQUEST_KIND = {"time": "Xin thêm giờ", "app": "Xin mở ứng dụng", "site": "Xin mở trang web", "revoke": "Thu hồi đồng thuận"}

MISSION_NEW = "Bố mẹ giao nhiệm vụ: {title}. Làm xong được thêm {minutes} phút."
MISSION_APPROVED = "Bố mẹ đã duyệt nhiệm vụ \"{title}\": bạn được thêm {minutes} phút."
MISSION_RETURNED = "Bố mẹ trả lại nhiệm vụ \"{title}\": làm nốt rồi báo lại nhé."
MISSION_STATUS = {"open": "Đang chờ bạn làm", "done": "Đã báo xong, chờ bố mẹ duyệt", "approved": "Đã được thưởng"}

AGENT_DOWN = "Dịch vụ Giờ Xanh trên máy này đang không chạy, nên chưa xem được giờ còn lại."


def format_minutes(minutes: float | None) -> str:
    """Giống formatDuration của web: 0 -> "0 phút", 60 -> "1 giờ", 135 -> "2 giờ 15 phút". Chưa biết thì "—"."""
    if minutes is None:
        return "—"
    n = max(0, round(minutes))
    hours, rest = divmod(n, 60)
    if hours == 0:
        return f"{rest} phút"
    return f"{hours} giờ" if rest == 0 else f"{hours} giờ {rest} phút"


def clock_text(stamp: str | None) -> str:
    """"2026-10-22T13:30:00Z" -> giờ:phút theo giờ máy này. Không đọc được thì trả về chuỗi rỗng."""
    if not stamp:
        return ""
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%H:%M")
    except ValueError:
        return ""


def day_time(stamp: str | None) -> str:
    """Giờ và ngày cho danh sách "bố mẹ đã xem": "20:29 22/10"."""
    if not stamp:
        return ""
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone().strftime("%H:%M %d/%m")
    except ValueError:
        return ""


def icon_state(status: dict | None) -> IconState:
    """Màu chấm trên biểu tượng. Không có trạng thái (agent không chạy) hay mất kết nối máy chủ đều hiện là "offline"."""
    if not status or status.get("state") != "active":
        return "offline"
    decision = status.get("decision") or {}
    if decision.get("state") == "block":
        return "block"
    if decision.get("state") == "remind":
        return "remind"
    return "ok"


def tooltip(status: dict | None) -> str:
    """Dòng chữ hiện khi rê chuột vào biểu tượng (Windows cắt ở 127 ký tự)."""
    if not status:
        return "Giờ Xanh: chưa kết nối với dịch vụ trên máy này"
    if status.get("state") != "active":
        return "Giờ Xanh: máy này đã ngừng được quản lý"
    today = status.get("today") or {}
    if today.get("remainingMinutes") is None:
        return "Giờ Xanh: đang chờ chính sách từ bố mẹ"
    decision = status.get("decision") or {}
    if decision.get("state") == "block" or (status.get("pausedUntil") and decision.get("reason")):
        return f"Giờ Xanh: {decision.get('reason', 'đang bị chặn')}"[:127]
    return f"Giờ Xanh: còn {format_minutes(today['remainingMinutes'])} hôm nay"[:127]


def open_missions(missions: list[dict]) -> list[dict]:
    """Nhiệm vụ còn việc để làm hoặc đang chờ duyệt, cũ trước mới sau."""
    return sorted((m for m in missions if m.get("status") in ("open", "done")), key=lambda m: m.get("createdAt", ""))


def pending_time_request(requests: list[dict]) -> dict | None:
    """Yêu cầu xin giờ đang chờ bố mẹ (máy chủ chỉ cho một cái cùng lúc)."""
    return next((r for r in requests if r.get("kind") == "time" and r.get("status") == "pending"), None)


def describe_request(request: dict) -> str:
    """"Xin thêm giờ · 30 phút · Làm bài tập"."""
    parts = [REQUEST_KIND.get(request.get("kind", ""), "Yêu cầu")]
    if request.get("minutes"):
        parts.append(f"{request['minutes']} phút")
    if request.get("reason"):
        parts.append(request["reason"])
    return " · ".join(parts)
