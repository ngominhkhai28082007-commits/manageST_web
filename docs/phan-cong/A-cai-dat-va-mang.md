# Phần của thành viên A: cài dịch vụ và kiểm tra mạng

**Người làm:** ______________________ (MSSV ____________)
**Các mục đề:** F2.6 (DoH), F2.7 (đổi DNS), M1 (ảnh Wireshark)
**Cần:** một máy Windows 10/11 (nên là máy ảo hoặc máy phụ), quyền quản trị, Wireshark kèm Npcap.
**Thời gian:** khoảng 4 đến 6 giờ.

Việc của bạn là **chứng minh bằng ảnh và kết quả thật** những phần mà mã đã viết nhưng chưa ai chạy trên máy thật. Kết quả khác dự kiến vẫn là kết quả tốt: cứ ghi đúng những gì thấy, rồi báo lại để sửa mã hoặc ghi vào phần giới hạn.

> **Trước khi bắt đầu:** tạo điểm khôi phục (Start → "Create a restore point" → Create). Bước cài đổi DNS của card mạng và thêm luật tường lửa. Nếu hỏng, mục "Cách thoát khẩn" ở cuối giúp quay lại.

---

## Phần 0. Chuẩn bị môi trường (làm một lần, cả B cũng cần)

### 0.1. Cài công cụ
- Python 3.12, `uv` (https://docs.astral.sh/uv; nếu không có thì dùng `python -m venv` và `pip install`), Node (để chạy web), Git.
- Wireshark: https://www.wireshark.org, khi cài **chọn cài Npcap**.
- Lấy mã nguồn: `git clone` rồi `git checkout feature/hoan-thien` (hoặc nhánh nhóm đang dùng).

### 0.2. Dựng máy chủ và web
Mở PowerShell **thường** (không cần quản trị):

```powershell
cd D:\Projects\manageST_web\server
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -e ".[dev]"
$env:OGK_DEV_MODE = "1"
.venv\Scripts\python.exe -m uvicorn ogk_server.main:create_app --factory --port 8000
```
Để cửa sổ này mở. Chi tiết hơn: `server/README.md`.

Mở cửa sổ thứ hai, chạy web (nếu muốn dùng giao diện phụ huynh thật, không phải bản bấm thử):

```powershell
cd D:\Projects\manageST_web\web
npm install
npm run dev
```

### 0.3. Tạo tài khoản phụ huynh và mã ghép nối
1. Mở web, đăng ký tài khoản phụ huynh (mật khẩu tối thiểu 10 ký tự).
2. Thêm một trẻ, nhập tuổi (6 đến 11 thì có chính sách mặc định sẵn).
3. Lấy **mã ghép nối 8 ký tự** của trẻ đó.

### 0.4. Ghép nối agent
```powershell
cd D:\Projects\manageST_web\agent
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -e ".[dev]" -e ..\server
.venv\Scripts\python.exe -m ogk_agent pair --server http://127.0.0.1:8000
```
Nhập mã 8 ký tự, đọc nội dung đồng thuận, gõ `đồng ý`. Chạy thử `.venv\Scripts\python.exe -m ogk_agent status` thấy "đang được quản lý" là xong.

### 0.5. Thêm tên miền bị chặn để thử
Trên web phụ huynh → trang Ứng dụng & Tên miền → thêm một tên miền vào danh sách chặn, ví dụ `example.org`. Đợi khoảng một phút (agent lấy chính sách mới). **Ghi lại tên miền bạn dùng** vào bảng kết quả bên dưới.

### 0.6. Cài dịch vụ (mở PowerShell bằng *Run as administrator*)
```powershell
cd D:\Projects\manageST_web\agent
.venv\Scripts\python.exe -m ogk_agent setup-folder
.venv\Scripts\python.exe -m ogk_agent install-service --enforce --child-user <tên-tài-khoản-Windows-của-trẻ>
```
- Nếu `--child-user` báo tài khoản đó là Administrators thì chương trình in cảnh báo và cách đổi sang Người dùng tiêu chuẩn. Làm theo, vì thử nghiệm sẽ đúng thực tế hơn. Ghi lại cảnh báo này (đề F5.7).
- Kiểm tra: `sc query GioXanhAgent` phải báo `RUNNING`.
- **Đăng xuất rồi đăng nhập lại bằng tài khoản của trẻ**: biểu tượng "Giờ Xanh" phải hiện ở khay hệ thống.

### 0.7. Kiểm tra DNS đã được đổi
```powershell
ipconfig /all
```
Ở card mạng đang dùng, "DNS Servers" phải là `127.0.0.1`. Nếu không phải, dừng lại và báo nhóm (kèm toàn bộ kết quả `ipconfig /all` và `sc query GioXanhAgent`).

---

## Phần 1. F2.7: đổi DNS sang 8.8.8.8 vẫn bị chặn

Mở PowerShell **bằng tài khoản của trẻ** (không quản trị) cho các lệnh dưới. Thay `example.org` bằng tên miền đã chặn ở 0.5.

| Bước | Lệnh hoặc thao tác | Kết quả mong đợi |
|---|---|---|
| 1 | `nslookup example.org` | `Non-existent domain` (NXDOMAIN) |
| 2 | `nslookup example.com` (tên miền **không** bị chặn) | Có địa chỉ IP |
| 3 | `nslookup example.org 8.8.8.8` | **Hết thời gian chờ** (`DNS request timed out`) vì tường lửa chặn UDP 53 |
| 4 | `nslookup -vc example.org 8.8.8.8` (dùng TCP) | Hết thời gian chờ, vì luật TCP 53 |
| 5 | Đổi DNS card mạng sang 8.8.8.8 bằng tay (Settings → Network → thuộc tính card mạng → DNS) | Có thể cần quyền quản trị; ghi lại có đổi được không |
| 6 | Mở `http://example.org` trong trình duyệt | Vẫn bị chặn hoặc không mở được |
| 7 | Trả DNS về như cũ (mục Cách thoát khẩn, hoặc chọn lại tự động) | |

Xem luật tường lửa mà dịch vụ đã thêm:

```powershell
Get-NetFirewallRule -Name "GioXanh-*" | Format-Table Name, Enabled, Direction, Action
```
Phải thấy 3 luật: `GioXanh-DNS-UDP`, `GioXanh-DNS-TCP`, `GioXanh-DoT`, đều `Block`, `Outbound`.

**Ghi vào báo cáo một đoạn về giới hạn** (đây là điểm giảng viên hay hỏi): luật chỉ áp dụng cho **tiến trình của người dùng đăng nhập**; quản trị viên có thể tắt luật; VPN, điện thoại, hoặc thiết bị khác trong mạng không bị chặn. Nếu bước 5 đổi được DNS nhưng bước 6 vẫn bị chặn, đó là bằng chứng cho thấy tường lửa có tác dụng ngay cả khi DNS bị đổi.

**Chụp ảnh:** bước 1, 2, 3, 4, kết quả `Get-NetFirewallRule`, và bước 6.

---

## Phần 2. F2.6: bật DoH trên Chrome

Dịch vụ khi chạy với `--enforce` ghi chính sách trình duyệt tắt DoH (`DnsOverHttpsMode = off` cho Chrome, Edge, Brave; và chính sách tương tự cho Firefox). Trình duyệt sẽ hiện "do tổ chức quản lý": trẻ thấy được, không ẩn.

| Bước | Thao tác | Kết quả mong đợi |
|---|---|---|
| 1 | Chạy `reg query "HKLM\SOFTWARE\Policies\Google\Chrome" /v DnsOverHttpsMode` | Giá trị `off` |
| 2 | Mở Chrome → `chrome://policy` → bấm "Reload policies" | Có dòng `DnsOverHttpsMode = off`, nguồn "Platform" |
| 3 | Chrome → Settings → Privacy and security → Security → "Use secure DNS" | Công tắc **bị xám và có chữ "Managed by your organization"** |
| 4 | Mở `http://example.org` (tên miền bị chặn) | Vẫn bị chặn |
| 5 | Thử bằng Firefox hoặc Edge nếu có: kiểm tra `about:policies` (Firefox) hoặc `edge://policy` | Ghi lại |
| 6 | **Thử vượt:** mở `https://dns.google/resolve?name=example.org` (tên điểm cuối DoH) | Không vào được vì DNS proxy trả NXDOMAIN cho `dns.google` |
| 7 | Thử xóa chính sách: dùng tài khoản quản trị xóa khóa registry, mở lại Chrome, bật DoH | Ghi lại: DoH vẫn không dùng được hay dùng được? (Đây là giới hạn: quản trị viên gỡ được chính sách.) Sau đó **khôi phục** bằng cách cài lại dịch vụ hoặc nhập lại khóa |

**Chụp ảnh:** bước 2, 3, 4, 6.

Nếu bước 3 không xám (Chrome vẫn cho bật DoH), **ghi lại và báo nhóm ngay**. Đó là lỗi cần AI sửa mã, không phải việc bạn làm sai.

---

## Phần 3. M1: ảnh Wireshark luồng DNS thật

### 3.1. Chuẩn bị
1. Mở Wireshark **bằng quyền quản trị**.
2. Chọn hai card: **Npcap Loopback Adapter** (proxy nghe ở 127.0.0.1, nên luồng từ trình duyệt tới proxy đi qua loopback) và card mạng thật (Wi-Fi hoặc Ethernet), giữ phím Ctrl khi bấm để chọn cả hai, rồi Start.
3. Ô lọc hiển thị: `dns`.

### 3.2. Hai thí nghiệm
**Thí nghiệm 1: tên bị chặn.** Xóa gói cũ (Ctrl+E để dừng, bắt đầu lại), rồi chạy `nslookup example.org`.

Mong thấy:
- Một truy vấn từ máy tới `127.0.0.1` (loopback).
- Một trả lời `NXDOMAIN` (`Rcode: No such name`) từ `127.0.0.1`.
- **Không có** gói DNS nào đi qua card mạng thật cho tên này.

**Thí nghiệm 2: tên được phép.** Bắt lại từ đầu, chạy `nslookup example.com`.

Mong thấy:
- Truy vấn tới `127.0.0.1`.
- Một truy vấn thứ hai từ máy ra DNS gốc (ví dụ 8.8.8.8 hoặc DNS của nhà mạng) trên card mạng thật.
- Trả lời từ DNS gốc, rồi trả lời từ `127.0.0.1`.

### 3.3. Chụp ảnh
Với mỗi thí nghiệm, chụp **hai ảnh**:
1. Danh sách gói (có cột Source, Destination, Info).
2. Bấm vào gói trả lời, mở rộng phần "Domain Name System (response)" để thấy cờ (`Flags`), `Rcode` và các bản ghi. Ảnh này khớp với phần "giải mã từng byte" trong báo cáo kỹ thuật mạng.

Lưu vào `docs/ky-thuat-mang/anh/` với tên: `m1-ten-bi-chan-danh-sach.png`, `m1-ten-bi-chan-giai-ma.png`, `m1-ten-duoc-phep-danh-sach.png`, `m1-ten-duoc-phep-giai-ma.png`. Lưu thêm tệp gói `.pcapng` nếu dung lượng nhỏ (nên dưới 1 MB), đặt cùng thư mục.

**Lưu ý riêng tư:** trước khi lưu, tắt các ứng dụng đang chạy ngầm khác, và nhìn lại danh sách gói để chắc rằng không có tên miền cá nhân hiện trong ảnh.

---

## Bảng ghi kết quả (điền trực tiếp, rồi gửi lại cho nhóm)

**Máy thử:** hệ điều hành ______________ · máy ảo hay máy thật ______ · card mạng ______________
**Tên miền chặn đã dùng:** ______________

| # | Việc | Kết quả thật | Đạt như mong đợi? | Tên ảnh |
|---|---|---|---|---|
| 0.6 | `sc query GioXanhAgent` | | ☐ Có ☐ Không | |
| 0.7 | DNS card mạng là 127.0.0.1 | | ☐ Có ☐ Không | |
| F2.7-1 | `nslookup` tên chặn | | ☐ Có ☐ Không | |
| F2.7-3 | `nslookup` tên chặn qua 8.8.8.8 | | ☐ Có ☐ Không | |
| F2.7-4 | Như trên, dùng TCP | | ☐ Có ☐ Không | |
| F2.7-5 | Đổi DNS tay sang 8.8.8.8 | | ☐ Có ☐ Không | |
| F2.7-6 | Trang chặn trên trình duyệt | | ☐ Có ☐ Không | |
| F2.6-3 | Công tắc "Use secure DNS" bị xám | | ☐ Có ☐ Không | |
| F2.6-6 | `dns.google` không vào được | | ☐ Có ☐ Không | |
| M1-1 | Tên chặn: không gói nào ra card thật | | ☐ Có ☐ Không | |
| M1-2 | Tên cho phép: có truy vấn ra DNS gốc | | ☐ Có ☐ Không | |

**Chuyện bất ngờ hoặc lỗi gặp phải (dán nguyên văn thông báo lỗi):**

______________________________________________________________

---

## Cách thoát khẩn (khi máy mất mạng, hoặc làm xong)

1. Mở PowerShell **quản trị**:
   ```powershell
   cd D:\Projects\manageST_web\agent
   .venv\Scripts\python.exe -m ogk_agent uninstall-service
   ```
   Lệnh này gỡ dịch vụ, xóa luật tường lửa `GioXanh-*`, xóa chính sách DoH và dữ liệu của agent; DNS card mạng được trả khi dịch vụ dừng (nếu chưa, làm bước 3 bên dưới).
2. Kiểm tra: `ipconfig /all` phải hết `127.0.0.1` ở DNS; `Get-NetFirewallRule -Name "GioXanh-*"` phải báo không tìm thấy.
3. Nếu máy vẫn mất mạng: Settings → Network → thuộc tính card mạng → DNS → chọn "Automatic (DHCP)". Hoặc chạy `netsh interface ip set dns name="Wi-Fi" source=dhcp` (đổi tên card cho đúng).
4. Nếu vẫn hỏng: dùng điểm khôi phục đã tạo.

**Tình huống nên dừng và báo nhóm ngay:** dịch vụ không chạy; DNS không đổi; mất mạng sau khi cài; trẻ (tài khoản thường) không gỡ được ứng dụng. Cái cuối vi phạm Quy định 4 và phải được sửa.

## Gửi lại cho nhóm
- Thư mục ảnh `docs/ky-thuat-mang/anh/`.
- Bảng kết quả ở trên (chụp màn hình hoặc dán vào tin nhắn).
- Sau đó nhờ AI cập nhật `01-doi-chieu-yeu-cau.md`, `05-van-dap.md` và `BaoCaoKyThuatMang.docx`.
