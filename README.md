# Giờ Xanh: quản lý thời gian sử dụng màn hình của trẻ em

Hệ thống giúp phụ huynh và trẻ **cùng** quản lý thời gian dùng máy tính. Phụ huynh đặt quota, lịch tuần, danh sách ứng dụng và
tên miền, duyệt yêu cầu xin thêm giờ và xem báo cáo. Trẻ thấy đồng hồ còn lại, xin thêm giờ và xem lại **đúng dữ liệu** mà phụ huynh đang xem.

App dựa trên sự đồng thuận của hai bên, không chạy ngầm:

- Phụ huynh và trẻ cùng đọc và đồng ý ở bước ghép nối. Trẻ không đồng ý thì máy không được kích hoạt.
- Chỉ thu thập thời gian dùng máy, tên ứng dụng đang mở và tên miền (không có nội dung trang). Không ghi phím, tin nhắn, ảnh màn hình, camera, micro, mật khẩu.
- Trẻ xem lại được đúng dữ liệu của mình ở "Màn hình minh bạch"; mọi lần phụ huynh xem báo cáo đều vào nhật ký.
- Trẻ có thể gửi yêu cầu thu hồi đồng thuận (phụ huynh chỉ có nút xác nhận) hoặc tự gỡ app. Phụ huynh có nút xóa toàn bộ dữ liệu của trẻ; dữ liệu tự xóa sau 90 ngày.

## Trạng thái của bản này

| Phần | Thư mục | Trạng thái |
|---|---|---|
| Web: dashboard phụ huynh, máy trẻ (mô phỏng trên trình duyệt), đăng ký, đăng nhập, quên mật khẩu, trang giới thiệu, chính sách | `web/` | Xong, dùng được |
| Máy chủ OGK-Server (FastAPI + SQLite WAL): tài khoản, ghép nối, chính sách, lệnh, yêu cầu, báo cáo, nhật ký, WebSocket | `server/` | Xong, dùng được |
| Tài liệu kỹ thuật, wireframe, logo | `docs/`, `wireframe/`, `design/` | Xong |
| OGK-Agent cho Windows, lõi: ghép nối có đồng ý của trẻ, heartbeat, chính sách, đếm giờ bằng cảm biến Windows thật, sổ tay SQLite, chuông WebSocket, biểu tượng ở khay hệ thống (đồng hồ, xin thêm giờ, Màn hình minh bạch, thu hồi đồng thuận, gỡ) | `agent/` | Xong |
| OGK-Agent, **chặn thật** (`run --enforce`): khóa máy, đóng ứng dụng bị chặn, ép SafeSearch | `agent/` | Xong |
| OGK-Agent, **Windows Service** (`install-service`): dịch vụ `GioXanhAgent` chạy dưới SYSTEM, tự khởi động lại sau 5 giây, thư mục dữ liệu có ACL | `agent/` | Đã cài và thử trên máy thật (tài khoản trẻ là người dùng tiêu chuẩn) |
| OGK-Agent, **DNS proxy** `127.0.0.1:53` và `[::1]:53`: chặn tên miền, trỏ DNS card mạng về proxy, tường lửa chặn DNS và DoH đi vòng, tự hồi phục khi ổ cắm UDP hỏng | `agent/` | Đã thử: kết quả và giới hạn ở [docs/ky-thuat-mang/ket-qua-chan-dns.md](docs/ky-thuat-mang/ket-qua-chan-dns.md) |

Còn lại của phần mạng (xem [docs/phan-cong/A-cai-dat-va-mang.md](docs/phan-cong/A-cai-dat-va-mang.md)): thử khóa máy khi hết quota và tới giờ ngủ trên máy trẻ, khởi động từ USB, gỡ bằng mật khẩu phụ huynh trên máy đã cài dịch vụ, và kiểm `uninstall-service` xong thì DNS cùng tường lửa về như cũ. Kết quả đo trên hai máy thật (30/11/2026) ở [docs/ra-soat/06-kiem-thu-hai-may.md](docs/ra-soat/06-kiem-thu-hai-may.md).

Những chỗ đang làm giả hoặc chưa làm: mã OTP quên mật khẩu hiện ra ngay trong phản hồi khi bật `OGK_DEV_MODE` (chưa nối cổng SMS thật);
đăng nhập Google là giả lập (chưa kiểm tra `id_token`) nên máy chủ chỉ cho dùng khi bật `OGK_DEV_MODE`, chạy thật thì từ chối. Chi tiết ở `docs/bao-cao-web.md`, mục 12.

## Cần cài trước

- [Node.js](https://nodejs.org/) 20.19 trở lên (bản 20) hoặc 22.12 trở lên (đã thử với Node 24)
- [Python](https://www.python.org/downloads/) 3.12 (tích "Add python.exe to PATH" khi cài)

Mọi lệnh chạy từ thư mục gốc của dự án, trong PowerShell. Thử ngày 28/12/2026 từ một bản sao sạch: cài thư viện cho cả web, máy chủ và agent mất khoảng 1 đến 2 phút (chưa kể tải Node.js và Python).

## Chạy thử nhanh (không cần máy chủ)

```bash
cd web
npm install
npm run dev
```

Mở http://localhost:5173. Bản này dùng "máy chủ giả" ngay trong trình duyệt, có sẵn dữ liệu mẫu và đồng hồ giả.
Đăng nhập phụ huynh bằng tài khoản mẫu: tên đăng nhập `an.me`, mật khẩu `matkhau123` (hoặc số điện thoại `0912345678`).
Mở thêm một tab ở http://localhost:5173/may-tre để xem máy của trẻ; hai tab tự thấy nhau.

## Chạy với máy chủ thật

Mở hai cửa sổ dòng lệnh.

**Cửa sổ 1, máy chủ** (cổng 8000):

```powershell
cd server
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
$env:OGK_DEV_MODE = "1"
.venv\Scripts\python.exe -m uvicorn ogk_server.main:create_app --factory --port 8000
```

Trên Linux hoặc macOS: dùng `.venv/bin/python` và `OGK_DEV_MODE=1 .venv/bin/python -m uvicorn ...`.
Nếu có `uv`: `uv venv .venv --python 3.12` rồi `uv pip install --python .venv/Scripts/python.exe -e ".[dev]"`.
Tài liệu API tương tác: http://127.0.0.1:8000/docs.

**Cửa sổ 2, web nối máy chủ:**

```bash
cd web
npm install
npm run dev:api
```

Mở http://localhost:5173 (đúng là `localhost`, vì máy chủ chỉ cho phép địa chỉ này gọi API). Bản này chưa có dữ liệu: bạn đăng ký tài khoản mới, hoặc nạp dữ liệu mẫu bằng **cửa sổ 3**:

```powershell
cd server
$env:OGK_DEV_MODE = "1"
.venv\Scripts\python.exe -m ogk_server.seed
```

Lệnh này tạo tài khoản demo `an.me` / `matkhau123`, trẻ Bé An và 7 ngày số liệu.

## Cài agent trên máy Windows của trẻ

Cần Windows 10 hoặc 11, Python 3.12 và máy chủ đang chạy (mục trên).

**Bước 1, cài và ghép nối.** Trên web phụ huynh: Trẻ em và thiết bị > Thêm thiết bị, đồng ý để lấy mã 8 ký tự. Rồi trên máy trẻ:

```powershell
cd agent
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m ogk_agent pair --server http://127.0.0.1:8000
```

Nhập mã, đọc phần dữ liệu được thu thập, gõ `đồng ý`. Máy chủ ở máy khác thì bắt buộc dùng HTTPS: xem "Bật TLS" trong [server/README.md](server/README.md).

**Bước 2, chọn một trong hai cách chạy.**

*Chạy thử (chỉ đếm giờ và nhắc, không khóa máy, không đổi DNS).* Mở hai cửa sổ trong thư mục `agent`, mỗi cửa sổ một lệnh:

```powershell
.venv\Scripts\python.exe -m ogk_agent run
```

```powershell
.venv\Scripts\python.exe -m ogk_agent tray
```

*Cài thành dịch vụ (chặn thật).* Mở PowerShell bằng **Run as administrator**, vào thư mục `agent`, thay `TenTaiKhoanCuaTre` bằng tên tài khoản Windows của trẻ:

```powershell
.venv\Scripts\python.exe -m ogk_agent install-service --enforce --child-user TenTaiKhoanCuaTre
```

Sau đó đăng xuất rồi đăng nhập lại để biểu tượng đồng hồ hiện ở khay; thiếu biểu tượng quá 60 giây thì agent tự dừng.
Cách này **khóa máy và đóng ứng dụng thật**, trỏ DNS của card mạng về `127.0.0.1`, thêm ba luật tường lửa và tắt DoH của trình duyệt.

**Gỡ:** trẻ bấm "Gỡ Giờ Xanh" ở biểu tượng khay, hoặc chạy trong cửa sổ quản trị (trả lại DNS, tường lửa và xóa dữ liệu trên máy):

```powershell
.venv\Scripts\python.exe -m ogk_agent uninstall-service
```

## Kịch bản thử khoảng 5 phút

1. Đăng ký tài khoản phụ huynh (`/dang-ky`). Xong thì màn "Thêm thiết bị" mở ra: nhập tên trẻ, năm sinh, tên máy, hệ điều hành.
2. Đọc phần dữ liệu được thu thập, tích đồng ý, bấm "Tôi đồng ý, tạo mã ghép nối": màn hình hiện mã 8 ký tự (ví dụ `ABCD 2345`).
3. Bấm "Mở máy của trẻ để thử" (tab mới, `/may-tre/ghep-noi`), nhập mã, tích "Mình đã đọc và hiểu", bấm "Mình đồng ý". Tab phụ huynh tự báo "Đã ghép nối thành công".
4. Trên máy trẻ, mở "Công cụ demo" (chỉ có ở bản bấm thử) và bấm "Cộng 15 phút sử dụng" vài lần. Số liệu hiện ở Tổng quan và Báo cáo của phụ huynh sau vài giây.
5. Trên máy trẻ, bấm biểu tượng đồng hồ rồi "Xin thêm giờ", chọn số phút và lý do, gửi. Phụ huynh vào "Yêu cầu" và bấm "Duyệt". Máy trẻ báo "Bố mẹ cho thêm 30 phút" gần như ngay.
6. Vào "Báo cáo" (nút 7 ngày hoặc 30 ngày) và "Nhật ký truy cập". Trên máy trẻ mở "Màn hình minh bạch": số liệu giống hệt của phụ huynh.

## Kiểm thử

```bash
cd web && npm test          # 229 test giao diện và logic
cd web && npm run lint      # oxlint
cd web && npm run build     # kiểm tra kiểu (tsc) rồi đóng gói
cd server && .venv/Scripts/python.exe -m pytest     # 227 test máy chủ
cd agent && .venv/Scripts/python.exe -m pytest      # 438 test agent, có 25 kịch bản e2e với máy chủ thật (cách cài và chạy: agent/README.md)
```

Ảnh chụp và nhật ký chạy test để nộp kèm: [docs/ket-qua-test/](docs/ket-qua-test/README.md) (trong bản nộp là thư mục `tests/`).

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `web/` | Chính là `/dashboard` của đề. Web React 19 + Vite + TypeScript + Tailwind v4. Hai kho dữ liệu: giả (`src/data/`) và nối máy chủ (`src/data/remote/`) |
| `server/` | OGK-Server: FastAPI, SQLAlchemy, SQLite. Mã trong `ogk_server/`, test trong `tests/` |
| `agent/` | OGK-Agent cho máy Windows của trẻ (Python 3.12): mã trong `ogk_agent/`, test trong `tests/` |
| `docs/` | `bao-cao-web.md`: luồng chạy, API, mạng, đăng nhập, SMS và OTP; thiết kế và kế hoạch giao diện |
| `wireframe/` | Wireframe các màn hình (SVG, PNG) |
| `design/logo/` | Nguồn logo Giờ Xanh |
| `Architecture.md` | Kiến trúc hệ thống theo slide: agent, máy chủ, dashboard, giao thức |

## Tài liệu

- [Kiến trúc hệ thống](Architecture.md)
- [Báo cáo kỹ thuật web](docs/bao-cao-web.md)
- [Máy chủ OGK-Server](server/README.md): biến môi trường, nhóm API, TLS
- [Web](web/README.md): hai cách chạy và các lệnh
- [OGK-Agent](agent/README.md): ghép nối, chạy, dữ liệu thu thập, cài thành dịch vụ
- [Kết quả chặn tên miền và DNS](docs/ky-thuat-mang/ket-qua-chan-dns.md): số đo trên máy thật và giới hạn đã biết
- [Quy định làm việc](CLAUDE.md) và [hướng dẫn Git](HUONG-DAN-GIT.md)
