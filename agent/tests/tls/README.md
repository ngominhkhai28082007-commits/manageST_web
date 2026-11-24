# Chứng chỉ chỉ dùng cho test (E1)

Tạo bằng `openssl` (đi kèm Git cho Windows), hạn 100 năm, cho `localhost` và `127.0.0.1`.
**Khóa riêng ở đây là công khai, chỉ để chạy test: không bao giờ dùng cho máy chủ thật.**

| Tệp | Vai trò trong test |
|---|---|
| `may-chu.pem`, `may-chu.key` | Chứng chỉ tự ký của máy chủ thật: agent ghim chứng chỉ này |
| `ke-gia-mao.pem`, `ke-gia-mao.key` | Máy chủ giả mạo: cùng tên `localhost`, khác khóa. Agent phải từ chối |
| `ca-gia-dinh.pem` | CA riêng của gia đình (khóa riêng của CA đã bỏ, không cần cho test) |
| `ky-boi-ca.pem`, `ky-boi-ca.key` | Chứng chỉ máy chủ do CA trên ký: ghim CA thì đổi chứng chỉ máy chủ vẫn chạy |
