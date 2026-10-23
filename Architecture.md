# Architecture — Hệ thống quản lý màn hình trẻ em

> Nguồn: slide "4. Kiến trúc hệ thống" — mục 4.1 (Sơ đồ tổng thể) và 4.2 (Thành phần và trách nhiệm).
> Bảng 4.2 đã ghi lại ở mục 5. Hàng đầu của bảng (OGK-Agent — Service) nằm ở trang trước, chưa có trong ảnh.
> Những chỗ **(suy ra)** là mình diễn giải từ tên thành phần, cần đối chiếu lại với slide gốc.

## 1. Sơ đồ tổng thể

```
    MÁY CỦA TRẺ (Windows 10/11)                               MÁY CHỦ (LAN hoặc VPS lab)
+--------------------------------------------+                +------------------------------------+
| OGK-Agent (Python)                         |                | OGK-Server (FastAPI)               |
|  +--------------------------------------+  |                |  +------------------------------+  |
|  | Windows Service (SYSTEM)             |  |     HTTPS      |  | /auth /enroll /policy        |  |
|  |  - Policy Enforcer                   |  |    TLS 1.2+    |  | /events /commands            |  |
|  |  - Screen-time Counter               |  |  <=========>   |  | /reports /audit              |  |
|  |  - App Controller                    |  | heartbeat 60s  |  +------------------------------+  |
|  |  - DNS Proxy 127.0.0.1:53            |  |                |  | SQLite + SQLAlchemy          |  |
|  |  - Local cache (SQLite)              |  |   WebSocket    |  | (policy, event, audit)       |  |
|  +--------------------------------------+  |    lệnh gấp    |  +------------------------------+  |
|        ^ named pipe / localhost            |                +------------------------------------+
|  +--------------------------------------+  |                                 |
|  | Tray UI (quyền user)                 |  |                                 | HTTPS
|  |  - Đồng hồ còn lại                   |  |                  +-----------------------------+
|  |  - Nút 'Xin thêm giờ'                |  |                  | Dashboard phụ huynh (web)   |
|  |  - Màn hình minh bạch                |  |                  | Lịch - Báo cáo              |
|  +--------------------------------------+  |                  +-----------------------------+
+--------------------------------------------+
                                                                Cấu hình từ xa, mọi thiết bị
```

Tóm tắt luồng:

```
Dashboard phụ huynh --HTTPS--> OGK-Server <==HTTPS/TLS1.2+ + WebSocket==> OGK-Agent
                                                                              |
                                                          named pipe / localhost
                                                                              v
                                                                          Tray UI
```

## 2. Máy của trẻ — OGK-Agent (Python, Windows 10/11)

Gồm 2 phần chạy với quyền khác nhau:

### 2.1 Windows Service (chạy quyền SYSTEM)

| Thành phần | Vai trò (suy ra) |
|---|---|
| Policy Enforcer | Áp dụng chính sách (giờ được dùng, giới hạn) do server gửi xuống |
| Screen-time Counter | Đếm thời gian sử dụng màn hình của trẻ |
| App Controller | Quản lý/chặn ứng dụng theo chính sách |
| DNS Proxy `127.0.0.1:53` | Proxy DNS cục bộ, lọc/ghi nhận truy vấn tên miền |
| Local cache (SQLite) | Lưu cục bộ chính sách và sự kiện, để vẫn chạy khi mất mạng |

### 2.2 Tray UI (chạy quyền user)

Giao diện hiển thị cho trẻ ở khay hệ thống:

- **Đồng hồ còn lại**: thời gian còn được dùng.
- **Lý do bị chặn**: khi bị chặn, trẻ được biết vì sao (slide mục 4.2).
- **Nút "Xin thêm giờ"**: trẻ gửi yêu cầu thêm thời gian lên phụ huynh.
- **Màn hình minh bạch**: trẻ xem được những gì phụ huynh đang xem về mình.

### 2.3 Kết nối nội bộ

Tray UI chạy trong phiên của người dùng và nói chuyện với Windows Service qua
**named pipe** hoặc **HTTP `127.0.0.1` có token cục bộ** (không đi ra mạng).

## 3. Máy chủ — OGK-Server (FastAPI)

Đặt ở **mạng LAN hoặc VPS lab**.

### 3.1 API endpoints

| Endpoint | Mục đích (suy ra) |
|---|---|
| `/auth` | Xác thực (phụ huynh, agent) |
| `/enroll` | Đăng ký thiết bị của trẻ vào hệ thống |
| `/policy` | Cấp/lấy chính sách quản lý |
| `/events` | Nhận sự kiện từ agent (thời gian dùng, ứng dụng...) |
| `/commands` | Gửi lệnh tới agent |
| `/reports` | Báo cáo tổng hợp cho phụ huynh |
| `/audit` | Nhật ký kiểm toán: ai đã làm gì |

### 3.2 Lưu trữ

**SQLite (chế độ WAL) + SQLAlchemy** (ORM) với 3 nhóm dữ liệu: `policy`, `event`, `audit`.

### 3.3 Công nghệ và bảo vệ

- **FastAPI + Uvicorn + TLS**.
- **Phân trang** cho danh sách dài và **giới hạn tần suất (rate limit)** cho API.

## 4. Dashboard phụ huynh (web)

- Kết nối tới OGK-Server qua **HTTPS**.
- Chức năng: **cấu hình từ xa** gồm quota, lịch tuần, danh sách ứng dụng/tên miền, duyệt yêu cầu,
  xem báo cáo (Lịch - Báo cáo).
- Công nghệ: **Jinja2 + HTMX** hoặc **React nhẹ**.
- Slide ghi phải dùng được trên trình duyệt điện thoại, nhưng **quyết định ngày 23/10/2026: chỉ làm bản máy tính**.

## 5. Thành phần và trách nhiệm (slide mục 4.2)

| Thành phần | Trách nhiệm chính | Ghi chú kỹ thuật |
|---|---|---|
| OGK-Agent — Tray UI | Giao diện dành cho trẻ: thời gian còn lại, lý do bị chặn, gửi yêu cầu | Chạy trong phiên người dùng; giao tiếp với service qua named pipe hoặc HTTP 127.0.0.1 có token cục bộ |
| OGK-Server | Xác thực phụ huynh, quản lý thiết bị/trẻ, phát hành chính sách, nhận sự kiện, tổng hợp báo cáo, ghi nhật ký kiểm toán | FastAPI + Uvicorn + TLS; SQLite với WAL; phân trang và giới hạn tần suất (rate limit) |
| Dashboard phụ huynh | Cấu hình từ xa: quota, lịch tuần, danh sách ứng dụng/miền, duyệt yêu cầu, xem báo cáo | Jinja2 + HTMX hoặc React nhẹ; phải dùng được trên trình duyệt điện thoại |
| Kho dữ liệu cục bộ | Bản sao chính sách gần nhất + hàng đợi sự kiện | SQLite trong ProgramData với ACL chỉ SYSTEM/Administrators được ghi |

Hàng "OGK-Agent — Service" (thường nằm ngay trên hàng Tray UI) nằm ở trang trước, chưa chụp được.
Vai trò các thành phần của Service ở mục 2.1 vẫn là **suy ra**.

Ý nghĩa của "Kho dữ liệu cục bộ": agent giữ **bản chính sách gần nhất**, nên khi mất mạng vẫn áp dụng được
chính sách; sự kiện xếp vào **hàng đợi** và gửi lên server khi có mạng lại. ACL giới hạn quyền ghi để
trẻ (quyền user thường) không sửa được chính sách hay xóa sự kiện.

## 6. Giao thức giữa Agent và Server

| Kênh | Chi tiết | Dùng cho |
|---|---|---|
| HTTPS | TLS 1.2 trở lên | Mọi truyền tải dữ liệu |
| Heartbeat | Mỗi **60 giây** | Agent báo "còn sống", đồng bộ chính sách/sự kiện |
| WebSocket | Kết nối giữ mở | **Lệnh gấp** từ server xuống agent (không phải chờ chu kỳ heartbeat) |

## 7. Đối chiếu với Quy định 4 (minh bạch & đồng thuận)

Kiến trúc này đã có sẵn phần nền cho tính minh bạch, nhưng cần giữ khi cài đặt:

- **Tray UI luôn hiển thị** cho trẻ (đồng hồ, nút xin thêm giờ). Không được ẩn icon hay tiến trình.
- **Màn hình minh bạch** phải đọc từ **cùng nguồn dữ liệu** với dashboard phụ huynh, để trẻ thấy đúng những gì phụ huynh thấy.
- Agent chạy quyền SYSTEM nên càng cần: màn hình đồng thuận lúc `/enroll`, và cách **gỡ/thu hồi đồng thuận** rõ ràng.
- **DNS Proxy** thu thập tên miền truy cập → phải được nêu rõ trong màn hình đồng thuận.
- `/audit` nên ghi cả việc phụ huynh xem dữ liệu của trẻ, để trẻ cũng thấy được.

## 8. Điểm cần xác nhận lại với slide gốc

- Hàng "OGK-Agent — Service" của bảng 4.2 (trang trước, chưa chụp).
- Ý nghĩa chính xác của "OGK" (chưa thấy giải thích trong phần ảnh).
- Các cột "Vai trò/Mục đích (suy ra)" ở mục 2.1 và 3.1 có khớp với slide không.
