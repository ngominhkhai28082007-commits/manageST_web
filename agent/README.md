# OGK-Agent

Phần mềm trên **máy Windows của trẻ** (theo `Architecture.md`, mục 2): đếm giờ dùng máy, đối chiếu chính sách do OGK-Server gửi xuống,
và báo số phút đã dùng về máy chủ. Viết bằng Python 3.12.

> **Cả 5 lát đã có mã** (xem "Đã làm và chưa làm"). Chạy `run` thì agent **chỉ đếm giờ và ghi nhật ký**; thêm `--enforce` thì **chặn thật**
> (khóa máy, đóng ứng dụng). Muốn chạy bền trên máy của trẻ thì cài thành Windows Service bằng `install-service --enforce` trong cửa sổ quản trị
> (bật luôn DNS proxy, xem mục "Dịch vụ Windows" bên dưới). Kết quả thử chặn DNS trên máy thật nằm ở `../docs/ky-thuat-mang/ket-qua-chan-dns.md`.

## Hình dung

Agent là **bảo vệ tòa nhà** đặt trên máy của trẻ:

- Mỗi 60 giây gọi về văn phòng (máy chủ) báo "tôi còn đây" và nhận bảng nội quy mới. Việc gấp thì văn phòng rung **chuông** (WebSocket) để bảo vệ làm ngay.
- Đếm trẻ dùng máy bao lâu, mở ứng dụng nào, ghi vào **sổ tay riêng** (SQLite trên máy). Mất mạng vẫn ghi, có mạng lại thì gửi bù, không bao giờ gửi trùng.
- Khi máy ngừng được quản lý (thu hồi đồng thuận, gỡ): **ngừng ghi ngay** và xóa những gì đã thu thập khỏi máy.

## Chạy thử

Cần máy chủ đang chạy (xem `server/README.md`) và phụ huynh đã bấm "Tôi đồng ý, tạo mã ghép nối" trên web để có mã 8 ký tự (máy gửi kèm dấu vân tay: băm của mã máy Windows).

```bash
cd agent
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"      # ".[tray]" nếu chỉ cần biểu tượng khay, không cần chạy test

.venv/Scripts/python.exe -m ogk_agent pair --server http://127.0.0.1:8000   # nhập mã, đọc nội dung, gõ "đồng ý"
# máy chủ ở máy khác thì bắt buộc HTTPS và agent ghim chứng chỉ (xem "Bật TLS" trong server/README.md):
#   ... pair --server https://192.168.1.5:8443 --ca ca.pem        (CA của gia đình)
#   ... pair --server https://192.168.1.5:8443 --fingerprint "..." (dấu vân tay SHA-256 in ở máy chủ)
.venv/Scripts/python.exe -m ogk_agent run                                    # chạy; Ctrl+C để dừng
.venv/Scripts/python.exe -m ogk_agent tray                                   # (cửa sổ khác) biểu tượng ở khay hệ thống cho trẻ
.venv/Scripts/python.exe -m ogk_agent status                                 # xem trạng thái
.venv/Scripts/python.exe -m ogk_agent uninstall                              # trẻ tự gỡ, xóa sạch dữ liệu trên máy
```

`--data-dir` đổi nơi lưu dữ liệu (mặc định `%LOCALAPPDATA%\OGK-Agent`), `--timezone` đổi múi giờ (mặc định `Asia/Ho_Chi_Minh`, phải khớp `OGK_TIMEZONE` của máy chủ).
`run --heartbeat 5 --sample 2` rút ngắn chu kỳ để thử nhanh (mặc định 60 và 5 giây).
`run --http-proxy [CỔNG]` bật thêm proxy HTTP/HTTPS cục bộ ở `127.0.0.1:8899` (điểm cộng của đề F2): với trang `http://` chặn được theo đường dẫn (danh sách "Đường dẫn bị chặn" của phụ huynh), với `https://` chỉ chặn theo tên miền vì **không giải mã HTTPS** (không cài chứng chỉ gốc giả, không đọc nội dung trang, không ghi đường dẫn nào). Đặt Windows dùng proxy này ở Cài đặt > Mạng và Internet > Proxy > Dùng máy chủ proxy, địa chỉ `127.0.0.1`, cổng `8899`.

`dns-proxy [--port 53] [--upstream 8.8.8.8]` chạy riêng DNS proxy để thử bằng `nslookup tên-miền 127.0.0.1` (lát 5, mới chuyển tiếp, chưa chặn).
`run --enforce` bật **chặn thật**: ứng dụng bị chặn được yêu cầu đóng êm (như bấm X, kịp lưu bài), quá 5 giây vẫn chạy thì bị đóng hẳn, và biểu tượng khay mở cửa sổ nói rõ lý do. Hết giờ, tới giờ ngủ hay bố mẹ bấm "Khóa ngay" thì máy khóa như Win+L; mở khóa mà vẫn bị chặn thì có 20 giây đọc lý do (cửa sổ Đồng hồ tự mở) rồi máy khóa lại. Không có `--enforce` thì agent chỉ ghi nhật ký. Không bao giờ đóng Explorer, Task Manager, màn hình khóa, terminal hay chính Giờ Xanh (`enforce_windows.PROTECTED`).

## Biểu tượng khay hệ thống (Tray UI, lát 2)

`python -m ogk_agent tray` mở một biểu tượng đồng hồ ở khay hệ thống (góc dưới bên phải, có thể nằm trong mũi tên "hiện biểu tượng ẩn").
**Agent chỉ chạy khi biểu tượng chạy** (đề F5.9): quá 60 giây không thấy biểu tượng hỏi tới thì agent tự dừng, không ghi, không chặn, không gửi gì; mở lại biểu tượng là chạy tiếp. Không có cờ nào tắt được việc này.
Một chấm nhỏ ở góc biểu tượng cho biết trạng thái: không chấm là bình thường, vàng là đang nhắc, đỏ là đáng lẽ bị chặn, xám là không nối được agent.
Rê chuột vào để xem giờ còn lại. Bấm trái để mở cửa sổ **Đồng hồ**; bấm phải để chọn các cửa sổ khác:

| Cửa sổ | Trẻ thấy gì, làm được gì |
|---|---|
| Đồng hồ | Giờ còn lại hôm nay, thanh đã dùng, giờ đã dùng theo bốn nhóm ứng dụng, lý do nếu đang nhắc hoặc bị chặn, việc sắp tới (giờ ngủ), yêu cầu đang chờ, lần cập nhật cuối |
| Xin thêm giờ | Chọn 15 phút, 30 phút hoặc 1 giờ và một lý do; gửi cho bố mẹ; hủy yêu cầu đang chờ. Bố mẹ trả lời thì có thông báo nhỏ |
| Màn hình minh bạch | Đúng dữ liệu bố mẹ thấy (cùng một nguồn `/transparency` của máy chủ): hôm nay, 7 ngày, những lần bố mẹ đã xem, các yêu cầu của trẻ |
| Cài đặt và đồng thuận | Danh sách bố mẹ thấy và không thấy; **gửi yêu cầu thu hồi đồng thuận** (bố mẹ chỉ có nút xác nhận); **gỡ Giờ Xanh** ngay, không cần chờ ai; hoặc bố mẹ gỡ bằng mật khẩu của mình (cần có mạng, có ghi nhật ký) |

Không có nút ẩn biểu tượng hay thoát (Quy định 4): trẻ phải luôn thấy Giờ Xanh đang chạy. Biểu tượng chỉ tự biến mất khi máy ngừng được quản lý (thu hồi, gỡ), và trẻ được báo trước. Nếu agent không chạy, cửa sổ nói thẳng điều đó thay vì im lặng.
Khi chưa khóa máy thật, màn hình nói rõ "Bản này chưa khóa máy thật: nó chỉ báo cho bạn biết", để trẻ không hiểu nhầm. Cửa sổ nổi trên cùng tới khi trẻ đóng (nút X hoặc phím Esc).

### Vì sao hai tiến trình, và cổng nội bộ

```
 Tray UI (quyền người dùng) ── HTTP 127.0.0.1 + mã bí mật ──►  agent  ── HTTPS ──►  OGK-Server
   chỉ vẽ và hỏi                                              giữ token máy chủ
```

- **Tray không giữ token máy chủ.** Token là "chìa khóa" của cả máy; chỉ agent giữ. Về sau agent chạy quyền SYSTEM (lát 4) thì tiến trình quyền thường của trẻ không đọc được token. Tray chỉ hỏi agent, agent hỏi máy chủ hộ.
- **Cổng chỉ nghe `127.0.0.1`, nhưng vẫn đòi mã bí mật** (file `local_api.json` trong thư mục dữ liệu, đổi mỗi lần agent khởi động). Không có mã thì trang web trẻ đang mở, hay một chương trình lạ trên máy, gọi được "gỡ app" hay "xin thêm giờ" thay trẻ. Cổng còn từ chối mọi yêu cầu có header `Origin` (trình duyệt luôn gắn khi một trang web gọi sang) và mọi `Host` lạ (chống DNS rebinding), giới hạn kích thước và thời gian đọc.
- Cổng tự viết bằng asyncio, không thêm thư viện: chỉ có vài đường dẫn và nó cần chạy cùng luồng với agent vì sổ tay SQLite chỉ dùng được ở luồng đã tạo nó.
- Agent vừa ngừng (thu hồi, gỡ) thì cổng còn trả lời thêm 12 giây, để Tray kịp báo đúng lý do thay vì tưởng agent bị hỏng.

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
 mỗi 5 giây (sample)                       mỗi 60 giây hoặc khi có chuông (sync)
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
| `agent.py` | Bộ não: `record_sample`, `sync_once`, vòng chạy, và `view()` cho Tray UI |
| `commands.py` | Việc làm cho từng loại lệnh (`grant-time`, `open-app`, `delete-data`, `policy`, `open-site`) |
| `api.py` | Gọi máy chủ; phân biệt ba loại lỗi: `Revoked` (403), `Unauthorized` (401), `Unreachable` (mất mạng) |
| `chime.py` | Kênh chuông WebSocket, tự nối lại |
| `local_api.py` | Cổng nội bộ `127.0.0.1` cho Tray UI: trạng thái hôm nay, yêu cầu của trẻ, màn minh bạch, tự gỡ. Có mã bí mật cục bộ |
| `tray/` | Tray UI: `icon.py` (logo vẽ bằng Pillow, chấm trạng thái), `ui.py` (bốn cửa sổ tkinter), `app.py` (pystray + vòng chạy), `client.py` (hỏi cổng nội bộ), `text.py` (chữ và quy tắc hiển thị) |
| `enroll.py` | Ghép nối: trẻ nhập mã, đọc, tự đồng ý |
| `sensors/` | Cảm biến: `windows.py` đọc ứng dụng đang mở và thời gian rảnh tay bằng `ctypes`, không cần cài thêm |
| `actions.py` | Việc làm sau khi quyết định. Lát 1: chỉ ghi nhật ký (`LogOnlyActions`) |
| `cli.py` | Dòng lệnh |

## Điều đáng biết khi đọc mã

- **Giờ thưởng agent tự cộng.** Máy chủ không tăng số bản chính sách khi phụ huynh cho thêm giờ, nên chỉ dựa vào ETag thì agent không thấy. Khi áp dụng lệnh `grant-time`, agent cộng vào sổ tay của mình. Khi tải chính sách, giờ thưởng chỉ được **nâng lên**, không bao giờ bị hạ xuống.
- **"Xóa toàn bộ dữ liệu" xóa trước, gửi sau.** Nếu gửi sự kiện cũ trước khi xóa thì dữ liệu "sống lại" trên máy chủ. Lệnh xóa được xử lý ngay sau heartbeat và trước bước gửi.
- **Quota là của trẻ, không phải của từng máy.** Mỗi heartbeat, máy chủ trả `othersToday`: số giây trẻ đã dùng hôm nay trên các máy khác đang được quản lý, theo ứng dụng. Agent lưu vào bảng `elsewhere` và cộng vào giờ đã dùng khi quyết định và khi hiện cho trẻ. Mất mạng thì dùng con số nhận lần cuối, nên có thể trễ vài phút so với máy kia.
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
| 2 | Tray UI: đồng hồ, xin thêm giờ, Màn hình minh bạch, gỡ app, gửi yêu cầu thu hồi | **Xong** (chạy bằng `tray`; cài thành dịch vụ thì tự chạy khi đăng nhập) |
| 3 | Chặn thật: khóa máy, đóng ứng dụng, nhận ứng dụng bằng SHA-256 | Có, bật bằng `run --enforce` |
| 4 | Windows Service (SYSTEM), trình cài và gỡ, quyền thư mục dữ liệu | **Đã cài và thử trên máy thật** (`install-service`, `setup-folder`, trẻ tự gỡ từ biểu tượng khay) |
| 5 | DNS Proxy `127.0.0.1:53` và `[::1]:53`: chặn tên miền, ép SafeSearch, trỏ DNS card mạng, luật tường lửa, tự hồi phục | **Đã thử trên máy thật**: chặn tên miền, hỏi thẳng DNS ngoài bị chặn, DoH của Chrome bị khóa, ảnh Wireshark luồng DNS (26/11). Còn lại: SafeSearch trên trình duyệt, VPN, khởi động USB và Safe Mode |

**Rủi ro đã biết cho các lát sau:**

- **Session 0 (lát 4) — đã xử lý phần cảm biến (21/11/2026).** Windows Service chạy ở "session 0" và không nhìn thấy cửa sổ của người dùng, nên từ nay **Tray lấy mẫu** (`WindowsSensor`, 5 giây một lần) và gửi `POST /sample` cho agent; agent dùng `PushedSensor` và kiểm mã tiến trình được báo khớp tệp chương trình đang chạy. Vì vậy **phải mở biểu tượng khay thì agent mới tính giờ**. Giới hạn: trẻ rành máy có thể gửi mẫu giả (THREATMODEL T20).
- **Token và sổ tay (lát 4) — có cách cài cho cả máy (21/11/2026).** Chạy `python -m ogk_agent setup-folder` **trong cửa sổ quản trị** để tạo `%ProgramData%\OGK-Agent`: SYSTEM và Administrators toàn quyền, tài khoản thường chỉ xem được danh sách tệp, **không đọc, không ghi** `agent.db`; riêng `local_api.json` thì đọc được để Tray dùng. Có thư mục này rồi thì agent và Tray tự dùng nó. Lưu ý: từ lúc đó agent phải chạy bằng quyền quản trị (hoặc thành dịch vụ ở C3) mới ghi được sổ tay. Chưa cài cho cả máy thì vẫn ở `%LOCALAPPDATA%`, trẻ đọc và ghi được.
- **Tên ứng dụng UWP.** Ứng dụng kiểu Store hiện dưới tên `applicationframehost` thay vì tên thật. Cần đọc tiến trình con của khung.
- **Dịch vụ Windows (lát 4, 21/11/2026).** Trong cửa sổ quản trị: `python -m ogk_agent install-service --enforce` tạo dịch vụ `GioXanhAgent` (tên hiển thị "Giờ Xanh - đếm giờ dùng máy (trẻ đã đồng ý)") chạy dưới SYSTEM, khởi động tự động, **Service Recovery** chạy lại sau 5 giây khi bị tắt ngang; tạo thư mục ProgramData có ACL (C2), chuyển sổ tay đã ghép nối sang đó, và đặt biểu tượng khay tự chạy khi đăng nhập. Gỡ: `python -m ogk_agent uninstall-service`. Thêm `--child-user <tên tài khoản của trẻ>` để bộ cài kiểm tài khoản đó **không phải quản trị viên** (đề F5.7); là quản trị viên thì in cảnh báo và cách đổi sang Người dùng tiêu chuẩn, không tự đổi quyền. Chạy `python -m ogk_agent check-account` bằng chính tài khoản của trẻ để kiểm lại. Dịch vụ ở session 0 không thấy màn hình, nên **Tray lấy mẫu và Tray chặn** theo lệnh dịch vụ gửi kèm phản hồi mỗi lần lấy mẫu (3 giây). Đã cài thử trên máy thật (23/11/2026): dịch vụ chạy, DNS card mạng về `127.0.0.1`, tài khoản trẻ không đổi được DNS, không tắt được dịch vụ, không đọc được `agent.db`. **Trẻ không phải quản trị viên vẫn tự gỡ được** (Quy định 4): bấm "Gỡ Giờ Xanh" ở biểu tượng khay, dịch vụ (quyền SYSTEM) báo máy chủ, xóa dữ liệu, rồi tự xóa đăng ký dịch vụ, mục tự chạy và thư mục ProgramData. Tệp chương trình (thư mục `agent`) vẫn nằm lại nhưng không còn chạy gì.
- **Chỉ có xin thêm giờ và thu hồi.** Xin mở ứng dụng và xin mở trang web đi cùng việc chặn thật (lát 3 và 5).
