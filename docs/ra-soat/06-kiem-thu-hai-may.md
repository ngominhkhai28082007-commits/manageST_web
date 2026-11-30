# Kiểm thử trên hai máy

> Soạn ngày 30/11/2026 trên `main` (commit `b013d06`).
> Đề không ghi rõ "phải thử trên hai máy", nhưng sơ đồ 4.1 vẽ máy trẻ và máy chủ (LAN hoặc VPS lab) tách riêng, F5 đòi TLS 1.2+ có ghim
> chứng chỉ, M4 đo độ trễ "từ dashboard đến máy trẻ", và mục 8 nói giảng viên sẽ cài thử trên máy sạch. Các số đo hiện có đều làm trên một
> máy qua loopback (`docs/ky-thuat-mang/du-lieu-do/README.md`, mục "Nói thẳng về giới hạn"). Tài liệu này liệt kê những việc cần làm lại
> trên hai máy thật để lấp chỗ đó.

## 0. Chuẩn bị

| | Máy A: máy chủ + phụ huynh | Máy B: máy của trẻ |
|---|---|---|
| Hệ điều hành | Windows (máy nhóm đang dùng) | Windows 10/11, **càng sạch càng tốt** (máy ảo cũng được nếu dùng mạng *bridged*, không dùng NAT) |
| Chạy gì | `server/` (uvicorn, HTTPS cổng 8443), `web/` (`npm run dev:api`) | `agent/` (`run` hoặc dịch vụ), biểu tượng khay |
| Tài khoản | Tài khoản của nhóm | Một tài khoản quản trị để cài, **một tài khoản Người dùng tiêu chuẩn cho trẻ** (F5.7) |

Việc làm một lần trước khi bắt đầu:

1. Hai máy cùng một mạng LAN (cùng wifi hoặc cùng switch). Ghi lại IP của máy A (`ipconfig`), ví dụ `192.168.1.5`.
2. Bật đồng bộ giờ trên cả hai máy (Cài đặt > Thời gian > Đồng bộ ngay), để nhật ký hai bên dễ đối chiếu. Riêng T9 sẽ cố ý đổi giờ máy B.
3. Máy A mở cổng 8443 trên tường lửa, **chỉ cho mạng Private**:
   `New-NetFirewallRule -DisplayName "Gio Xanh server" -Direction Inbound -Protocol TCP -LocalPort 8443 -Profile Private -Action Allow`
4. Tạo thư mục `docs/ket-qua-test/hai-may/` để lưu ảnh chụp và nhật ký. Đặt tên tệp theo mã việc, ví dụ `T4-khoa-ngay.png`.
5. Mạng của trường có thể tự thêm hậu tố DNS vào tên miền (ví dụ `hcmus.edu.vn`, xem lỗi test ngày 30/11). Khi thử bằng `nslookup`, nhớ gõ
   dấu chấm ở cuối tên: `nslookup example.org. 127.0.0.1`.

### Dựng máy chủ HTTPS trên máy A

Làm theo mục "Bật TLS" trong `server/README.md` (cách CA gia đình), với một thay đổi: trong `ext.cnf`, thêm `127.0.0.1` vào SAN để
dashboard trên chính máy A cũng gọi được qua HTTPS:

```
subjectAltName=IP:192.168.1.5,IP:127.0.0.1,DNS:gioxanh.lan
```

Chạy máy chủ (PowerShell, thư mục `server/`; thay `<khóa>` bằng một chuỗi ngẫu nhiên dài, không bật `OGK_DEV_MODE`):

```powershell
$env:OGK_SECRET_KEY = "<khóa>"; $env:OGK_DATABASE_URL = "sqlite:///./ogk-hai-may.db"; .venv\Scripts\python.exe -m uvicorn ogk_server.main:create_app --factory --host 0.0.0.0 --port 8443 --ssl-keyfile tls/key.pem --ssl-certfile tls/cert.pem
```

Dùng **cơ sở dữ liệu riêng** (`ogk-hai-may.db`): khóa mã hóa trường nhạy cảm dẫn xuất từ `OGK_SECRET_KEY`, nên mở `ogk.db` cũ (tạo bằng khóa
thử) với khóa mới thì tên trẻ, tên máy không giải mã được. Không bật chế độ phát triển thì không chạy được `seed`: đăng ký một tài khoản
phụ huynh mới trên dashboard (đăng ký không cần OTP). Giữ nguyên `<khóa>` cho mọi lần chạy lại máy chủ trong đợt thử.

Chạy dashboard (cửa sổ khác, thư mục `web/`). Node phải tin CA gia đình thì proxy của Vite mới nối được tới máy chủ HTTPS:

```powershell
$env:NODE_EXTRA_CA_CERTS = "..\server\tls\ca.pem"; $env:OGK_API_TARGET = "https://127.0.0.1:8443"; npm run dev:api
```

Mở `http://localhost:5173` trên máy A. Chép `server/tls/ca.pem` sang máy B (tệp công khai, không phải bí mật; **không** chép `ca.key`).

## 1. Danh sách việc

Mức ưu tiên: **Phải làm** là các mục báo cáo đang ghi "đo trên loopback" hoặc "chưa thử trên máy thật". **Nên làm** để vấn đáp chắc hơn.

| Mã | Việc | Mục của đề | Ưu tiên |
|---|---|---|---|
| T1 | Cài agent trên máy sạch theo đúng README, bấm giờ | Mục 8 (README 15 phút, "chạy được trên máy Windows sạch") | Phải làm |
| T2 | Ghép nối qua HTTPS, ghim chứng chỉ, thử máy chủ giả | F5 kênh truyền, P1 | Phải làm |
| T3 | Nhịp tim, trực tuyến và ngoại tuyến | P2 | Nên làm |
| T4 | Lệnh khẩn qua LAN: khóa ngay, mở khóa, cộng 15 phút | P3 (dưới 5 giây) | Phải làm |
| T5 | Đo độ trễ áp dụng chính sách qua LAN, 30 mẫu | M4.3 | Phải làm |
| T6 | Mất mạng thật trên máy trẻ | P4, M5.1 | Phải làm |
| T7 | Máy chủ ngừng hoạt động | M5.2 | Nên làm |
| T8 | Agent bị kết thúc (dịch vụ) | M5.3 | Nên làm |
| T9 | Chỉnh đồng hồ máy trẻ, máy chủ giữ giờ đúng | F1.5, M6 | Phải làm |
| T10 | Chặn thật trên máy trẻ (`--enforce`, dịch vụ, DNS) | F1.1, F2, M1 | Phải làm |
| T11 | Hai máy của cùng một trẻ dùng chung quota | F1 (PR #18) | Nên làm |
| T12 | Minh bạch, thu hồi đồng thuận, tự gỡ qua mạng | F3.3, F3.4, F4.1, Quy định 4 | Phải làm |
| T13 | Dashboard trên điện thoại qua LAN | Mục 8 ("dùng được trên trình duyệt điện thoại") | Nên làm |

## 2. Chi tiết từng việc

Mỗi việc ghi: **Làm**, **Mong đợi**, **Lưu lại** (bằng chứng). Kết quả thật (đạt, không đạt, số đo) ghi vào bảng ở mục 3.

### T1. Cài trên máy sạch theo README

- **Làm:** một bạn *không viết agent* ngồi máy B, chỉ đọc `README.md` và `agent/README.md`, cài từ đầu: Python 3.12, `uv`, tạo `.venv`, cài
  gói. Bấm giờ từ lúc mở README tới lúc `ogk_agent --help` chạy được. Ghi lại mọi chỗ phải hỏi hoặc phải đoán.
- **Mong đợi:** dưới 15 phút, không cần hỏi ai.
- **Lưu lại:** thời gian, danh sách chỗ vướng (để sửa README trước khi nộp).

### T2. Ghép nối qua HTTPS và ghim chứng chỉ

- **Làm:**
  1. Máy A: thêm trẻ, bấm "Tôi đồng ý, tạo mã ghép nối".
  2. Máy B: `.venv\Scripts\python.exe -m ogk_agent pair --server https://192.168.1.5:8443 --ca ca.pem`, nhập mã, trẻ đọc rồi tự gõ `đồng ý`.
  3. Thử phủ định (mỗi lần dùng một mã mới):
     - `pair --server http://192.168.1.5:8443`: agent phải từ chối `http://` tới máy khác.
     - Tạo một chứng chỉ tự ký khác (không do `ca.pem` ký), chạy máy chủ bằng chứng chỉ đó, rồi cho agent đã ghép nối chạy `run`: agent
       phải từ chối ngay ở bước bắt tay TLS, không gửi token.
     - Để mã hết 10 phút rồi mới nhập: phải bị từ chối.
- **Mong đợi:** ghép nối được với `--ca`; ba phép thử phủ định đều bị từ chối, có thông báo dễ hiểu.
- **Lưu lại:** ảnh màn hình terminal máy B (thành công và ba lần bị từ chối), ảnh dashboard máy A lúc trạng thái đổi thành "đã đồng ý".
  Nếu có Wireshark trên máy B: ảnh bắt gói lọc `tls.handshake` thấy phiên bản TLS 1.2 hoặc 1.3.

### T3. Nhịp tim, trực tuyến và ngoại tuyến

- **Làm:** máy B chạy `run` và `tray`. Xem thẻ "Thiết bị trực tuyến" trên máy A. Sau đó dừng agent (Ctrl+C) và đếm thời gian tới khi dashboard
  báo ngoại tuyến.
- **Mong đợi:** dashboard báo 1/1 trong vòng một nhịp tim (60 giây); báo ngoại tuyến sau khoảng 180 giây (`OGK_OFFLINE_AFTER_SECONDS`).
- **Lưu lại:** hai ảnh dashboard (trực tuyến, ngoại tuyến), thời gian đo được.

### T4. Lệnh khẩn qua LAN

- **Làm:** máy B chạy `run --enforce` và `tray`. Trên máy A, bấm lần lượt "Khóa ngay", "Mở khóa", "Cộng 15 phút", **mỗi nút 5 lần**.
  Một người bấm, một người nhìn máy B và bấm đồng hồ trên điện thoại. Có thể quay video màn hình cả hai máy cùng lúc.
- **Mong đợi:** máy B khóa hoặc mở khóa, hoặc khay cập nhật giờ còn lại, **trong vòng 5 giây** (đề P3). Trên loopback đo được khoảng
  0,4 giây; qua LAN có thể chậm hơn một chút.
- **Lưu lại:** video hoặc ảnh, cột "Lệnh đã gửi" của dashboard có trạng thái "đã áp dụng". Thời gian chính xác lấy ở T5.

### T5. Đo độ trễ áp dụng chính sách qua LAN (M4.3)

Không cần đồng bộ đồng hồ hai máy: máy chủ ghi `created_at` lúc tạo lệnh và `applied_at` lúc agent báo đã áp dụng, **cả hai theo đồng hồ
máy A**. Hiệu số là thời gian một vòng: máy chủ → chuông WebSocket → agent tải chính sách → agent báo lại. Con số này lớn hơn độ trễ thật
một chút (có thêm chiều báo về), nên là cận trên an toàn.

- **Làm:**
  1. Máy B chạy `run` và `tray`, kênh chuông đang nối (khay không báo lỗi).
  2. Trên máy A, đổi chính sách 30 lần (ví dụ đổi quota qua lại 120 và 121 phút, bấm Lưu), mỗi lần cách nhau ít nhất 10 giây.
  3. Lặp lại khi **chặn kênh chuông** (chỉ còn nhịp tim 60 giây) nếu muốn so sánh như số đo cũ `m4_policy_latency_heartbeat.json`.
  4. Lấy số đo trên máy A: dán cả khối dưới đây vào PowerShell ở thư mục `server/` (in ra số mẫu, p50, p95, max và 30 mẫu thô):

     ```powershell
     @'
     import sqlite3, statistics
     from datetime import datetime
     rows = sqlite3.connect("ogk.db").execute(
         "select created_at, applied_at from commands where kind='policy' and state='applied' order by created_at desc limit 30")
     r = sorted((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() for a, b in rows)
     if not r: raise SystemExit("Chua co lenh 'policy' nao o trang thai da ap dung.")
     print(len(r), "mau; p50", statistics.median(r), "s; p95", r[max(int(len(r) * 0.95) - 1, 0)], "s; max", r[-1], "s")
     print(r)
     '@ | .venv\Scripts\python.exe -
     ```

     Dòng `'@` phải nằm sát lề trái khi dán.

- **Mong đợi:** 30 mẫu, p95 dưới 5 giây khi có chuông.
- **Lưu lại:** dòng kết quả, và lưu danh sách 30 mẫu thô vào `docs/ky-thuat-mang/du-lieu-do/m4_policy_latency_lan.json` để cập nhật mục
  M4.3 của báo cáo. Ghi rõ phương pháp (đo một vòng theo đồng hồ máy chủ), loại mạng (wifi hay dây) và khoảng cách hai máy.

### T6. Mất mạng thật trên máy trẻ (P4, M5.1)

- **Làm:**
  1. Trẻ dùng máy B bình thường. Ghi số phút trên dashboard máy A.
  2. **Tắt wifi hoặc rút cáp máy B** trong khoảng 10 phút, trẻ vẫn dùng máy.
  3. Lúc mất mạng: mở khay xem giờ còn lại có giảm không. Thử một việc phải bị chặn (ứng dụng trong danh sách chặn) để xem chính sách trong
     bộ đệm có còn áp dụng không.
  4. Bật lại mạng, bấm đồng hồ tới khi dashboard máy A cập nhật số phút.
  5. Nếu có thời gian: để mất mạng 1 đến 2 giờ (tài liệu rà soát ghi "chưa thử mất mạng nhiều giờ").
- **Mong đợi:** lúc mất mạng agent vẫn đếm và vẫn chặn; có mạng lại thì gửi bù **đúng** số phút, không đếm trùng; dashboard từ "Ngoại tuyến"
  về "Trực tuyến".
- **Lưu lại:** ảnh khay lúc mất mạng, ảnh dashboard trước và sau, thời gian phục hồi. So số phút dashboard với số phút thật đã dùng.

### T7. Máy chủ ngừng hoạt động (M5.2)

- **Làm:** máy B đang chạy. Trên máy A, dừng uvicorn (Ctrl+C) 90 giây rồi chạy lại.
- **Mong đợi:** máy B không sập, vẫn đếm giờ và áp dụng chính sách cũ (xem "lần cập nhật cuối" trên cửa sổ Đồng hồ của khay); máy chủ chạy
  lại thì agent tự nối, kênh chuông tự nối lại.
- **Lưu lại:** thời gian từ lúc máy chủ chạy lại tới nhịp tim đầu tiên và tới lúc chuông nối lại. So với số đo một máy trong `m5_B_90.json`.

### T8. Agent bị kết thúc (M5.3)

- **Làm:** máy B cài dịch vụ: `install-service --enforce --child-user <tài khoản trẻ>` (cửa sổ quản trị). Chạy
  `docs\ky-thuat-mang\do-m5.ps1` (PowerShell quản trị; xem tham số ở đầu tệp, `-Adapter` đặt đúng tên card mạng của máy B). Sau đó đăng nhập
  bằng tài khoản trẻ, thử tắt dịch vụ trong Task Manager.
- **Mong đợi:** Service Recovery chạy lại dịch vụ sau khoảng 5 giây; tài khoản trẻ không tắt được dịch vụ; dashboard máy A thấy máy ngoại
  tuyến ngắn rồi trực tuyến lại (hoặc không kịp đổi nếu dưới 180 giây).
- **Lưu lại:** đầu ra của `do-m5.ps1`, ảnh thông báo từ chối của Task Manager.

### T9. Chỉnh đồng hồ máy trẻ (F1.5, M6)

Trên một máy, đổi giờ là đổi luôn giờ máy chủ, nên phần đối chiếu `serverTime` chưa thử được. Đây là lý do chính để làm hai máy.

- **Làm:**
  1. Máy B đang chạy, quota hôm nay còn ít (ví dụ 10 phút). Ghi giờ còn lại trên khay.
  2. **Lúc agent đang chạy:** tắt đồng bộ giờ, lùi đồng hồ máy B 3 giờ (đề F1.5).
  3. **Lúc agent đang tắt:** dừng agent, chỉnh giờ tiến 2 giờ, chạy lại agent.
  4. Thử qua nửa đêm: chỉnh máy B sang 23:58 rồi chờ sang ngày mới (lỗ hổng "đổi đồng hồ qua nửa đêm làm mới quota" ghi ở M6).
  5. Bật lại đồng bộ giờ.
- **Mong đợi:**
  - Bước 2: quota **không tăng**, khung giờ ngủ không đổi, dashboard máy A có dòng nhật ký "Giờ máy bị đổi".
  - Bước 3: agent thấy lệch quá 60 giây so với giờ máy chủ ở nhịp tim đầu tiên và ghi sự kiện.
  - Bước 4: quota không được làm mới.
- **Lưu lại:** ảnh khay trước và sau, ảnh nhật ký trên dashboard máy A, giờ của cả hai máy lúc thử.

### T10. Chặn thật trên máy trẻ

Tài liệu rà soát ghi F1.1 "chưa thử khóa thật trên máy". Máy B là máy để thử phần này, không làm phiền máy của nhóm.

- **Làm** (máy B, dịch vụ đã cài ở T8, đăng nhập bằng tài khoản trẻ):
  1. Đặt quota hôm nay 3 phút trên máy A. Dùng máy B và bấm đồng hồ.
  2. Chặn một ứng dụng (ví dụ Notepad), mở nó trên máy B.
  3. Chặn một tên miền trong bộ 50 tên miền kiểm thử (`docs/du-lieu-kiem-thu/ten-mien-kiem-thu.csv`), mở trên trình duyệt máy B, và chạy
     `nslookup <tên>. 127.0.0.1`.
  4. Đặt giờ ngủ bắt đầu sau 2 phút.
  5. Trẻ bấm "Xin thêm giờ" trên khay, phụ huynh duyệt trên máy A.
- **Mong đợi:** khóa máy ở phút thứ 4 (3 phút cộng 60 giây ân hạn của F1.4); Notepad được yêu cầu đóng, quá 5 giây thì bị đóng hẳn; tên miền
  trả NXDOMAIN; tới giờ ngủ thì khóa; duyệt xong thì mở lại và khay cập nhật giờ.
- **Lưu lại:** ảnh màn khóa, ảnh cửa sổ lý do trên khay, đầu ra `nslookup`, thời gian khóa thực tế. Nếu có Wireshark trên máy B: ảnh luồng DNS
  cho M1 (truy vấn đi qua `127.0.0.1:53` của máy trẻ thật).

### T11. Hai máy của cùng một trẻ dùng chung quota

- **Làm:** ghép nối thêm một agent trên **máy A** cho cùng trẻ đó (agent trên máy A dùng
  `python -m ogk_agent --data-dir <thư mục riêng> pair --server https://127.0.0.1:8443 --ca ..\server\tls\ca.pem`; `--data-dir` đứng
  **trước** tên lệnh, và dùng cùng `--data-dir` cho `run`, `tray`). Đặt quota 10 phút. Dùng máy A 5 phút, rồi dùng máy B.
- **Mong đợi:** máy B chỉ còn khoảng 5 phút; dashboard cộng đúng phút của cả hai máy, không đếm trùng phút dùng song song.
- **Lưu lại:** ảnh khay hai máy, ảnh dashboard. Xong thì gỡ agent trên máy A (`uninstall` với cùng `--data-dir`).

### T12. Minh bạch, thu hồi đồng thuận, tự gỡ qua mạng (Quy định 4)

- **Làm:**
  1. Phụ huynh mở báo cáo của trẻ trên máy A. Trẻ mở "Màn hình minh bạch" trên khay máy B.
  2. Trẻ gửi **yêu cầu thu hồi đồng thuận** từ khay máy B. Phụ huynh mở yêu cầu trên máy A.
  3. Ghép nối lại, rồi trẻ bấm **"Gỡ Giờ Xanh"** trên khay máy B lúc **đang mất mạng**.
- **Mong đợi:**
  - Bước 1: số liệu trên máy B **trùng** với dashboard máy A; máy B thấy dòng "phụ huynh đã xem" vừa tạo.
  - Bước 2: phụ huynh **chỉ có nút xác nhận**, không có nút từ chối; xác nhận xong thì máy B ngừng ghi ngay, biểu tượng khay báo rồi biến mất.
  - Bước 3: gỡ được ngay, không cần mạng và không cần phụ huynh.
- **Lưu lại:** ảnh hai màn hình đặt cạnh nhau ở bước 1; ảnh màn yêu cầu thu hồi trên máy A; ảnh khay sau khi gỡ.

### T13. Dashboard trên điện thoại qua LAN

- **Lưu ý:** khi không bật `OGK_DEV_MODE`, cookie phiên có cờ Secure nên **không đăng nhập được qua `http://192.168.1.5:5173`** trên điện
  thoại. Chọn một trong hai cách:
  - (đúng nhất) phục vụ dashboard qua HTTPS: `npm run build:api` rồi đặt `web/dist` sau một máy chủ HTTPS (Caddy, nginx), điện thoại cài
    `ca.pem` hoặc chấp nhận cảnh báo một lần;
  - (chỉ trong phòng lab) chạy máy chủ với `OGK_COOKIE_SECURE=0` và Vite với `--host 0.0.0.0`, ghi rõ trong báo cáo là cấu hình thử
    nghiệm.
- **Làm:** mở dashboard trên điện thoại, thử khóa ngay, duyệt yêu cầu xin thêm giờ, đổi quota.
- **Mong đợi:** không tràn ngang, các nút bấm được, lệnh tới máy B như T4.
- **Lưu lại:** ảnh chụp màn hình điện thoại.

## 3. Bảng ghi kết quả

| Mã | Ngày | Người làm | Kết quả (Đạt / Không đạt) | Số đo | Bằng chứng (tên tệp) | Ghi chú |
|---|---|---|---|---|---|---|
| T1 | | | | phút: | | |
| T2 | | | | | | |
| T3 | 30/11/2026 | Claude qua SSH | Đạt | trực tuyến ngay khi agent chạy; ngoại tuyến sau 182 s kể từ nhịp tim cuối (ngưỡng 180 s) | (ảnh chụp dashboard chưa lưu) | Đo bằng cách hỏi `/devices` mỗi 3 giây. |
| T4 | 30/11/2026 | Claude qua SSH | Đạt (số đo) | 15 lệnh (5 khóa, 5 mở khóa, 5 cộng 15 phút) đều "đã áp dụng": 0,46 đến 0,79 s, p50 0,48 đến 0,53 s | `du-lieu-do/p3_lenh_khan_lan.json` | Là `applied_at - created_at` theo đồng hồ máy chủ. **Chưa xác nhận bằng mắt** màn hình máy B có khóa thật. |
| T5 | 30/11/2026 | Claude qua SSH | Đạt | p50 0,49 s, p95 0,69 s, max 0,88 s (n = 30) | `du-lieu-do/m4_policy_latency_lan.json` | Cùng Wi-Fi, có chuông WebSocket, cách nhau 12 s. Chưa đo lúc chặn chuông. Chưa ghi khoảng cách hai máy. |
| T6 | 30/11/2026 | Claude, người dùng máy B | Đạt (số đo) | Wi-Fi tắt 602,7 s; có mạng lại thì nhịp tim đầu tới sau 24,7 s; máy chủ nhận đúng 600 s, bằng đúng số agent đánh dấu đã gửi, không trùng, hộp thư gửi rỗng | `du-lieu-do/m5_A_mat_mang_that.json` | Tắt card Wi-Fi thật. Số "thật" lấy từ chính agent. Chưa kiểm tra khay giảm giờ và chặn ứng dụng lúc mất mạng; chưa thử 1 đến 2 giờ. |
| T7 | 30/11/2026 | Claude qua SSH | Đạt | Máy chủ tắt 90 s; nhịp tim đầu sau 3,5 s kể từ khi máy chủ nghe lại; kênh chuông nối lại sau 32,6 s | `du-lieu-do/m5_hai_may_that.json` | Dịch vụ máy B vẫn chạy. Chuông chậm hơn số đo một máy (9,4 s) vì agent lùi thời gian thử lại. Không ai dùng máy B lúc đó nên chưa chứng minh "vẫn đếm giờ" bằng số phút. |
| T8 | 30/11/2026 | Claude qua SSH | Đạt (một phần) | Kết thúc tiến trình dịch vụ: chạy lại sau 5,24 s và 5,08 s; DNS proxy trả lời lại sau 6,56 s và 6,53 s; dashboard không báo ngoại tuyến | `du-lieu-do/m5_hai_may_that.json` | Cấu hình: chạy lại sau 5 s (hai lần đầu), 60 s (các lần sau). **Chưa thử** tài khoản trẻ tắt dịch vụ trong Task Manager. |
| T9 | 30/11/2026 | Claude qua SSH | Đạt một phần | Lùi 40 phút khi agent chạy: phát hiện, dashboard ghi sau 42 s. Tiến 2 giờ khi agent tắt: phát hiện ở nhịp tim đầu (61 s sau khi chạy) nhờ đối chiếu giờ máy chủ. Qua nửa đêm: agent giữ ngày 30/11, số giây đã dùng không bị làm mới | `du-lieu-do/m6_dong_ho_hai_may.json` | **Lùi 40 phút, không phải 3 giờ như đề**: CA mới tạo lúc 11:09 UTC nên lùi quá 45 phút thì TLS lỗi. Muốn đủ 3 giờ phải tạo lại CA lùi ngày hiệu lực và ghép nối lại. |
| T10 | 30/11/2026 | Claude qua SSH | Đạt một phần | Chặn tên miền: NXDOMAIN sau khoảng 1,5 s (chính sách áp dụng sau 0,62 s); 69/69 tên có thật trong bộ 90 đúng kỳ vọng. Chặn ứng dụng: Notepad bị đóng sau 4,07 s kể từ lúc mở. **Khóa khi hết quota: chưa đo** | `du-lieu-do/m1_f2_chan_that_hai_may.json` | Chạy trong phiên Admin, chưa đăng nhập `tre`. Quota chưa đo được vì hôm nay đã có +75 phút bonus từ T4 (agent chỉ tăng bonus): phải đo lại ở ngày mới. Agent chỉ chặn ứng dụng ở cửa sổ trước nhất. Ở chế độ dịch vụ, không có khay thì không áp dụng chính sách. Chưa thử giờ ngủ và xin thêm giờ. |
| T11 | 30/11/2026 | Claude, trẻ gõ đồng ý | Đạt | Máy A báo lên 180 s, máy B thấy đúng 180 s (không dội lại ứng dụng của chính B). Máy A thấy đúng 3420 s máy B đã báo. Bộ đếm của B = 3681,8 + 180 = 3861,8 s (64,4 phút); lệnh `status` chỉ in 61 phút vì chỉ tính riêng máy. Trễ cập nhật không quá khoảng 51 s (nhịp tim 60 s) | `du-lieu-do/f1_hai_may_chung_quota.json` | Gửi theo phút tròn nên khớp theo phút, 111,7 s lẻ của máy A còn chờ. Hai máy cùng dùng song song thì cộng đủ cả hai. Chưa kiểm khóa thật khi tổng hai máy vượt quota (đã có +75 phút bonus từ T4). Agent máy A đã gỡ, máy chủ ghi `uninstalled`. |
| T12 | | | | | | |
| T13 | | | | | | |

## 4. Sau khi làm xong

- Cập nhật `docs/ky-thuat-mang/du-lieu-do/README.md`: thêm tệp số đo LAN, sửa dòng "Một máy, mạng loopback".
- Cập nhật M4.3, M5 và M6 trong báo cáo kỹ thuật mạng, và các ô "Còn thiếu" của P3, P4, F1.1, F1.5 trong `01-doi-chieu-yeu-cau.md`.
- Việc nào không đạt thì ghi đúng như vậy, kèm lý do. Không ghi "đã thử" cho việc chưa làm.
- Việc **không** thử được trên hai máy trong thời gian ngắn: P5 (hết hạn chính sách sau 7 ngày mất kết nối), vẫn dựa vào test tự động.
