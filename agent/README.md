# OGK-Agent

Phần mềm trên **máy Windows của trẻ** (theo `Architecture.md`, mục 2): đếm giờ dùng máy, đối chiếu chính sách do OGK-Server gửi xuống,
và báo số phút đã dùng về máy chủ. Viết bằng Python 3.12.

> **Đây là lát 1 trong 5 lát** (xem "Đã làm và chưa làm"). Bản này **đếm giờ và ghi nhật ký, chưa chặn thật**: khi đáng lẽ phải khóa máy
> hay chặn ứng dụng, nó chỉ ghi một dòng "đáng lẽ sẽ…". Chạy bằng dòng lệnh, chưa phải Windows Service, chưa có biểu tượng ở khay hệ thống.

## Hình dung

Agent là **bảo vệ tòa nhà** đặt trên máy của trẻ:

- Mỗi 60 giây gọi về văn phòng (máy chủ) báo "tôi còn đây" và nhận bảng nội quy mới. Việc gấp thì văn phòng rung **chuông** (WebSocket) để bảo vệ làm ngay.
- Đếm trẻ dùng máy bao lâu, mở ứng dụng nào, ghi vào **sổ tay riêng** (SQLite trên máy). Mất mạng vẫn ghi, có mạng lại thì gửi bù, không bao giờ gửi trùng.
- Khi máy ngừng được quản lý (thu hồi đồng thuận, gỡ): **ngừng ghi ngay** và xóa những gì đã thu thập khỏi máy.

## Chạy thử

Cần máy chủ đang chạy (xem `server/README.md`) và phụ huynh đã bấm "Tôi đồng ý, tạo mã ghép nối" trên web để có mã 6 số.

```bash
cd agent
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"

.venv/Scripts/python.exe -m ogk_agent pair --server http://127.0.0.1:8000   # nhập mã, đọc nội dung, gõ "đồng ý"
.venv/Scripts/python.exe -m ogk_agent run                                    # chạy; Ctrl+C để dừng
.venv/Scripts/python.exe -m ogk_agent status                                 # xem trạng thái
.venv/Scripts/python.exe -m ogk_agent uninstall                              # trẻ tự gỡ, xóa sạch dữ liệu trên máy
```

`--data-dir` đổi nơi lưu dữ liệu (mặc định `%LOCALAPPDATA%\OGK-Agent`), `--timezone` đổi múi giờ (mặc định `Asia/Ho_Chi_Minh`, phải khớp `OGK_TIMEZONE` của máy chủ).
`run --heartbeat 5 --sample 2` rút ngắn chu kỳ để thử nhanh (mặc định 60 và 10 giây).

## Dữ liệu agent thu thập (Quy định 4)

| Có | Không bao giờ |
|---|---|
| Tên chương trình đang ở cửa sổ trước nhất (ví dụ `chrome`), viết thường | Tiêu đề cửa sổ, nội dung, địa chỉ trang |
| Số giây dùng máy theo ngày và theo ứng dụng | Tin nhắn, phím gõ, ảnh màn hình, camera, micro, mật khẩu |
| Trẻ rảnh tay bao lâu (chỉ để không tính giờ lúc trẻ đã rời máy) | Vị trí con trỏ, thao tác chuột |

Trẻ đọc đúng danh sách này (lấy từ máy chủ, cùng nguồn với màn đồng thuận trên web) và **tự gõ "đồng ý"** mới ghép nối được. Để trống là không đồng ý và không lưu gì.
Agent luôn chạy trong cửa sổ hiện rõ, không có chế độ ẩn. Trẻ gỡ được bất cứ lúc nào, kể cả khi mất mạng (`uninstall`).

## Luồng chạy

```
 mỗi 10 giây (sample)                      mỗi 60 giây hoặc khi có chuông (sync)
 ┌──────────────────────────┐             ┌────────────────────────────────────────────┐
 │ cảm biến: app đang mở,   │             │ 1. heartbeat  ──►  máy chủ                 │
 │ rảnh tay bao lâu         │             │ 2. làm các lệnh (cộng giờ, cho mở app,     │
 │        │                 │             │    xóa dữ liệu, chính sách mới), báo từng  │
 │        ▼                 │             │    nấc: đã nhận ► đã áp dụng               │
 │ bộ đếm giờ (SQLite)      │             │ 3. tải chính sách nếu đã đổi (ETag/304)    │
 │        │                 │             │ 4. đổi giây thành phút tròn, gửi lô sự kiện│
 │        ▼                 │             └────────────────────────────────────────────┘
 │ policy.evaluate()        │                         ▲ chuông WebSocket (chỉ báo "có việc")
 │ cho dùng / nhắc / chặn   │
 └──────────────────────────┘
```

Bất kỳ lúc nào máy chủ trả **403** (máy đã thu hồi hoặc đã gỡ): dừng đếm, bỏ dữ liệu đã thu thập, gỡ mọi chặn, và vòng chạy tự kết thúc.
Trả **401** (token không còn hợp lệ): coi như chưa ghép nối, xóa sạch.

## Các tệp

| Tệp | Việc |
|---|---|
| `policy.py` | `evaluate()`: hàm thuần quyết định cho dùng / nhắc / chặn. Phản chiếu đúng quy tắc của web (`schedule.ts`, `selectors.ts`) |
| `usage.py` | Bộ đếm giờ: cộng dồn giây, chỉ báo phút tròn, đóng dấu đúng ngày kể cả gửi muộn sau nửa đêm |
| `store.py` | Sổ tay SQLite: ghép nối, chính sách gần nhất, giây đã dùng, hàng đợi sự kiện, giờ thưởng, lệnh đã áp dụng |
| `agent.py` | Bộ não: `record_sample`, `sync_once`, vòng chạy |
| `commands.py` | Việc làm cho từng loại lệnh (`grant-time`, `open-app`, `delete-data`, `policy`, `open-site`) |
| `api.py` | Gọi máy chủ; phân biệt ba loại lỗi: `Revoked` (403), `Unauthorized` (401), `Unreachable` (mất mạng) |
| `chime.py` | Kênh chuông WebSocket, tự nối lại |
| `enroll.py` | Ghép nối: trẻ nhập mã, đọc, tự đồng ý |
| `sensors/` | Cảm biến: `windows.py` đọc ứng dụng đang mở và thời gian rảnh tay bằng `ctypes`, không cần cài thêm |
| `actions.py` | Việc làm sau khi quyết định. Lát 1: chỉ ghi nhật ký (`LogOnlyActions`) |
| `cli.py` | Dòng lệnh |

## Điều đáng biết khi đọc mã

- **Giờ thưởng agent tự cộng.** Máy chủ không tăng số bản chính sách khi phụ huynh cho thêm giờ, nên chỉ dựa vào ETag thì agent không thấy. Khi áp dụng lệnh `grant-time`, agent cộng vào sổ tay của mình. Khi tải chính sách, giờ thưởng chỉ được **nâng lên**, không bao giờ bị hạ xuống.
- **"Xóa toàn bộ dữ liệu" xóa trước, gửi sau.** Nếu gửi sự kiện cũ trước khi xóa thì dữ liệu "sống lại" trên máy chủ. Lệnh xóa được xử lý ngay sau heartbeat và trước bước gửi.
- **Một lệnh không bao giờ áp dụng hai lần.** Agent sập sau khi áp dụng nhưng trước khi báo "đã áp dụng" thì lệnh quay lại; `store.mark_applied` chặn việc cộng giờ lần nữa.
- **Phút gửi muộn vẫn đúng ngày.** Máy chủ gán phút theo ngày của thời điểm ghi, nên phút của hôm qua gửi sau nửa đêm được đóng dấu 23:59 hôm qua.
- **Không giữ kết nối rảnh quá 1 giây.** Máy chủ thường đóng kết nối rảnh sau 2 đến 5 giây; dùng lại đúng lúc đó gây `ReadError`. Đã tái hiện và sửa.
- **Một lần lấy mẫu tính tối đa 3 chu kỳ.** Máy ngủ đông hay treo vài giờ không bị tính thành vài giờ dùng máy.

## Thử

```bash
.venv/Scripts/python.exe -m pytest                  # tất cả
.venv/Scripts/python.exe -m pytest tests/test_e2e.py   # agent thật với server thật (cần: uv pip install -e ../server)
```

`test_e2e.py` dựng OGK-Server thật trên một cổng trống và cho phụ huynh thao tác bằng API của web: ghép nối, phút lên dashboard,
gửi lại không đếm trùng, đổi chính sách qua chuông, cộng giờ, xóa dữ liệu, thu hồi, trẻ tự gỡ.

## Đã làm và chưa làm

| Lát | Nội dung | Tình trạng |
|---|---|---|
| 1 | Lõi: ghép nối, heartbeat, chính sách, đếm giờ, sổ tay, chuông, lệnh, ngừng khi thu hồi | **Xong** (chưa chặn thật) |
| 2 | Tray UI: đồng hồ, xin thêm giờ, Màn hình minh bạch, gỡ app, gửi yêu cầu thu hồi | Chưa |
| 3 | Chặn thật: khóa máy, đóng ứng dụng | Chưa |
| 4 | Windows Service (SYSTEM), trình cài và gỡ, quyền thư mục dữ liệu | Chưa |
| 5 | DNS Proxy `127.0.0.1:53` | Chưa |

**Rủi ro đã biết cho các lát sau:**

- **Session 0 (lát 4).** Windows Service chạy ở "session 0" và **không nhìn thấy cửa sổ của người dùng**, nên `WindowsSensor` không chạy được trong dịch vụ. Cảm biến phải nằm trong tiến trình Tray UI (phiên của trẻ) rồi báo về dịch vụ qua named pipe, đúng như `Architecture.md` mục 2.3. Lát 2 nên thiết kế sẵn kênh này.
- **Token và sổ tay (lát 4).** Hiện nằm trong `%LOCALAPPDATA%`, trẻ đọc được. Bản Service cần đặt trong `ProgramData` với quyền chỉ SYSTEM/Administrators ghi (`Architecture.md` mục 5).
- **Tên ứng dụng UWP.** Ứng dụng kiểu Store hiện dưới tên `applicationframehost` thay vì tên thật. Cần đọc tiến trình con của khung.
- **Màn hình khóa.** Trẻ khóa máy rồi bỏ đi thì tối đa 5 phút (ngưỡng rảnh tay) vẫn bị tính là đang dùng.
