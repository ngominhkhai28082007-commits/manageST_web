"""Nội dung đồng thuận mà máy trẻ phải hiện cho trẻ đọc trước khi đồng ý. Khớp với nội dung màn hình của giao diện web."""

POLICY_VERSION = "1.2"

#: Cách nói với trẻ ("Bố mẹ sẽ thấy ...").
COLLECTED_FOR_CHILD = [
    "Thời gian bạn dùng máy",
    "Tên ứng dụng bạn đang mở",
    "Tên các trang web bạn vào và khoảng bao lâu (không có nội dung)",
    "Yêu cầu xin thêm giờ của bạn",
    "Những lần giờ trên máy bị chỉnh",
    "Số lần bạn bị chặn (mở ứng dụng bị chặn, máy bị khóa)",
]

NOT_COLLECTED_FOR_CHILD = [
    "Tin nhắn của bạn",
    "Phím bạn gõ",
    "Ảnh chụp màn hình",
    "Camera và micro",
    "Mật khẩu",
]
