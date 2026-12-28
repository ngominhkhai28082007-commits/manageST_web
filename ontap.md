# Tài Liệu Ôn Tập Vấn Đáp — Hệ Thống Giờ Xanh (OpenGuard Kids)

> Tài liệu tổng hợp câu hỏi và đáp án chuẩn bị cho buổi vấn đáp của thầy, bám sát **mã nguồn thực tế** trong `web/`, `server/`, `agent/` và kết quả đo đạc thực tế tại `docs/ky-thuat-mang/ket-qua-chan-dns.md` (một máy, 23–27/11/2026) cùng `docs/ra-soat/06-kiem-thu-hai-may.md` (hai máy thật qua LAN, 30/11/2026).

---

## MỤC LỤC NHANH
1. [Phần 1: Kiến trúc Server, Port & Cách hoạt động của Web chặn](#phần-1-kiến-trúc-server-port--cách-hoạt-động-của-web-chặn)
2. [Phần 2: Luồng hoạt động từ Phụ huynh → Mạng / Router → Máy Trẻ](#phần-2-luồng-hoạt-động-từ-phụ-huynh--mạng--router--máy-trẻ)
3. [Phần 3: Hướng dẫn bắt gói & phân tích bằng Wireshark](#phần-3-hướng-dẫn-bắt-gói--phân-tích-bằng-wireshark)
4. [Phần 4: Bộ câu hỏi chuyên sâu về Proxy (DNS Proxy & HTTP/HTTPS Proxy)](#phần-4-bộ-câu-hỏi-chuyên-sâu-về-proxy-dns-proxy--httphttps-proxy)
5. [Phần 5: Câu hỏi vấn đáp riêng cho từng thành viên (A, B, C)](#phần-5-câu-hỏi-vấn-đáp-riêng-cho-từng-thành-viên-a-b-c)
6. [Phần 6: Câu hỏi chung thầy có thể hỏi bất kỳ ai & số liệu cần nhớ](#phần-6-câu-hỏi-chung-thầy-có-thể-hỏi-bất-kỳ-ai--số-liệu-cần-nhớ)

---

## Phần 1: Kiến trúc Server, Port & Cách hoạt động của Web chặn

### 1.1. Hệ thống dùng những Server nào, Port nào, Giao thức gì?

| Máy | Thành phần | Địa chỉ : cổng | Giao thức | Vai trò |
|---|---|---|---|---|
| **Phụ huynh** | Web Dashboard (React 19 + Vite + TypeScript, `web/`) | `localhost:5173` (dev) | HTTP; gọi máy chủ qua HTTPS | Đặt quota, lịch tuần, danh sách chặn, duyệt yêu cầu, xem báo cáo |
| **Máy chủ** | OGK-Server (FastAPI + Uvicorn + SQLite WAL, `server/`) | `127.0.0.1:8000` (dev) · `0.0.0.0:8443` (LAN) · `443` (VPS) | HTTPS (TLS ≥ 1.2) + WebSocket `wss://` | Lưu dữ liệu, xác thực, phát chính sách, nhận sự kiện, gửi "chuông" báo có việc mới |
| **Trẻ** (dịch vụ `GioXanhAgent`, quyền SYSTEM) | DNS Proxy (`dns_proxy.py`) | `127.0.0.1:53` và `[::1]:53` | UDP 53 + TCP 53 | Chặn tên miền (`NXDOMAIN`), ép SafeSearch (`CNAME`), chuyển tiếp tên hợp lệ lên DNS thượng nguồn |
| | HTTP/HTTPS Proxy (`http_proxy.py`) — **tùy chọn**, bật bằng `--http-proxy`; người dùng tự đặt proxy trong Windows, agent không tự đặt | `127.0.0.1:8899` | TCP (HTTP và `CONNECT`) | Chặn theo đường dẫn với `http://`, theo tên miền với `https://` |
| | Local API (`local_api.py`) | `127.0.0.1:<cổng động>` (ghi trong `local_api.json`) | HTTP nội bộ + mã bí mật | Cầu nối giữa Tray (quyền user) và dịch vụ (quyền SYSTEM) |
| **Trẻ** (phiên người dùng) | Tray UI | không mở cổng | gọi Local API | Hiện biểu tượng, đồng hồ, màn hình minh bạch, thu hồi/gỡ |
| **Đường ra** | Agent → OGK-Server | → `8443` / `443` | HTTPS + WSS (agent tự mở, đi xuyên NAT) | Heartbeat 60 giây, nhận chuông, tải chính sách, gửi sự kiện |
| | Agent → DNS thượng nguồn | → cổng `53` | UDP / TCP | Chỉ tài khoản **SYSTEM** (agent) hỏi ra ngoài được |
| | Tường lửa Windows (3 luật Outbound Block) | UDP 53, TCP 53, TCP 853 (DoT) | — | Chặn tiến trình của người dùng đăng nhập gọi DNS thẳng ra ngoài |

---

### 1.2. Cách hoạt động của Web chặn (Website Blocking) trong Giờ Xanh

Hệ thống chặn website theo **4 lớp phối hợp** (không giải mã HTTPS để tôn trọng quyền riêng tư theo Quy định 4):

| Lớp | Cơ chế | Chặn được | Không chặn được |
|---|---|---|---|
| 1 | DNS Proxy (`NXDOMAIN`) | Tên miền và mọi tên con | Kết nối đã mở sẵn, VPN |
| 2 | Tường lửa + tắt DoH + DnsKeeper | Đường vòng DNS (`8.8.8.8`, DoT, DoH) | Dịch vụ chạy LocalSystem như WARP |
| 3 | HTTP proxy `:8899` (tùy chọn) | Đường dẫn của `http://` | Đường dẫn của `https://` (cố ý không giải mã) |
| 4 | SafeSearch (`CNAME`) | Google, Bing, YouTube, DuckDuckGo | Công cụ tìm kiếm không có cơ chế này |

Chi tiết từng lớp:

1. **Lớp 1 — DNS Proxy cục bộ (`127.0.0.1:53`):**
   - Khi cài dịch vụ (`install-service --enforce`), Agent trỏ DNS của card mạng (Wi-Fi/Ethernet) về `127.0.0.1` và `[::1]`.
   - Mọi truy vấn phân giải tên miền từ trình duyệt/ứng dụng trên máy trẻ đều đi qua `DnsProxy`.
   - `DomainFilter` kiểm tra tên miền theo **ranh giới nhãn (dấu chấm)**: chặn nếu `tên == mục_chặn` hoặc `tên.endswith("." + mục_chặn)`. Ví dụ chặn `facebook.com` sẽ chặn cả `www.facebook.com`, `m.facebook.com`.
   - Nếu bị chặn: Proxy **không chuyển tiếp ra ngoài**, tự trả về gói DNS **`NXDOMAIN` (RCODE = 3)** kèm bản ghi SOA `blocked.gioxanh.invalid` có **Negative TTL = 30 giây** (để khi phụ huynh bỏ chặn thì máy trẻ vào lại được nhanh). Áp dụng nhất quán cho cả truy vấn `A` (IPv4), `AAAA` (IPv6), và `HTTPS` (type 65).
   - Nếu được phép: Proxy chuyển tiếp (forward) truy vấn lên DNS thượng nguồn (ví dụ `8.8.8.8` hoặc DNS của router).

2. **Lớp 2 — Chặn vượt rào DNS (Firewall + Chặn DoH + DnsKeeper):**
   - **Tường lửa Windows:** Thêm 3 luật Outbound Block (`GioXanh-DNS-UDP`, `GioXanh-DNS-TCP`, `GioXanh-DoT`) chặn **tiến trình của người dùng đăng nhập (Interactive Users)** gọi thẳng ra cổng UDP 53, TCP 53, TCP 853. Dịch vụ `GioXanhAgent` chạy dưới tài khoản `SYSTEM` nên không bị luật này chặn, vẫn hỏi được DNS thượng nguồn.
   - **Chặn DNS-over-HTTPS (DoH):** Proxy trả `NXDOMAIN` cho 20 tên miền máy chủ DoH phổ biến (`dns.google`, `cloudflare-dns.com`, `mozilla.cloudflare-dns.com`...) và tên canary `use-application-dns.net` (báo Firefox tắt DoH); đồng thời ghi chính sách hệ thống tắt DoH trên Chrome, Edge, Brave (`DnsOverHttpsMode = off`) và Firefox.
   - **DnsKeeper (`system_dns.py`):** Cứ mỗi 15 giây kiểm tra lại DNS của card mạng. Nếu trẻ đổi mạng Wi-Fi khiến DHCP cấp lại DNS mới, `DnsKeeper` tự động trỏ card mạng về lại `127.0.0.1` và lấy DNS mới làm thượng nguồn.

3. **Lớp 3 — HTTP/HTTPS Proxy cục bộ (`127.0.0.1:8899`):**
   - Dùng để xử lý trường hợp cần **chặn theo đường dẫn (URL path)** như `youtube.com/shorts` (DNS chỉ biết tên miền, không biết đường dẫn).
   - Với `http://`: Proxy đọc được toàn bộ dòng yêu cầu `GET http://...`, kiểm tra hàm `path_blocked()`, nếu trùng trả trang `403 Forbidden` thông báo Giờ Xanh đã chặn.
   - Với `https://`: Trình duyệt gửi `CONNECT host:443`. Proxy chỉ kiểm tra `host` (tên miền), nếu bị chặn thì trả `403`, nếu cho phép thì nối ống (tunnel) hai đầu mà **không giải mã HTTPS**.

4. **Lớp 4 — Ép SafeSearch (`safesearch.py`):**
   - Khi truy vấn `www.google.com`, `www.bing.com`, `www.youtube.com`, `duckduckgo.com`, DNS Proxy trả bản ghi **`CNAME`** trỏ tới tên miền an toàn của hãng (`forcesafesearch.google.com`, `strict.bing.com`, `restrict.youtube.com`, `safe.duckduckgo.com`).

---

## Phần 2: Luồng hoạt động từ Phụ huynh → Mạng / Router → Máy Trẻ

### Câu hỏi trọng tâm: *Khi máy phụ huynh bấm chặn một website, nó gửi cái gì sang máy của trẻ, đi qua mạng nào, router nào, cơ chế ra sao?*

**Câu trả lời chuẩn:**

1. **Nguyên tắc cốt lõi: Phụ huynh KHÔNG gửi trực tiếp sang máy trẻ!**
   - Lý do mạng học: Máy của trẻ thường nằm **sau NAT của Router nhà** (có IP nội bộ dạng `192.168.1.x`, không có IP công cộng riêng, Router chặn mọi kết nối không mời từ ngoài đi vào). Do đó, Server hay máy phụ huynh không thể tự mở kết nối gọi thẳng vào máy trẻ.
   - Mọi giao tiếp đều đi qua **máy chủ trung tâm `OGK-Server`** (đặt trên VPS ngoài Internet hoặc máy chủ trong mạng LAN).

2. **Luồng đi từng bước khi phụ huynh chặn website (ví dụ chặn `facebook.com`):**
   - **Bước 1 — Phụ huynh → OGK-Server:**
     - Trên Dashboard Web (`localhost:5173`), phụ huynh thêm `facebook.com` vào danh sách chặn và bấm Lưu.
     - Trình duyệt gửi request **`PUT /policy/{childId}`** (JSON chứa `blockedDomains: ["facebook.com"]`, kèm cookie phiên `ogk_session` và header `X-CSRF-Token`) qua giao thức **HTTPS (TLS 1.2+)**.
     - Gói tin đi từ máy phụ huynh → qua Router/Wi-Fi của phụ huynh (NAT) → qua mạng Internet (hoặc LAN) → tới cổng `8443`/`443` (hoặc `8000` lúc dev) của **OGK-Server**.
   - **Bước 2 — Xử lý tại OGK-Server:**
     - Server xác thực phiên phụ huynh, kiểm tra quyền sở hữu trẻ, lưu chính sách mới vào **SQLite (WAL)** và **tăng `Policy.version`** lên 1 (ví dụ từ v30 lên v31), ghi nhật ký vào bảng `audit`.
     - Server kích hoạt **`ws.notify`** gửi một tín hiệu **"chuông báo"** (chỉ báo *"có việc mới"*, không chứa nội dung chính sách) qua kết nối **WebSocket (`/ws/agent`)** tới máy của trẻ.
   - **Bước 3 — OGK-Server → Máy trẻ (qua Router NAT như thế nào?):**
     - Từ khi khởi động, **OGK-Agent** trên máy trẻ đã **chủ động mở kết nối ra ngoài** tới OGK-Server: một kênh **WebSocket (`wss://`)** giữ mở liên tục (có gửi `ping/pong` mỗi ~20 giây để Router NAT không xóa phiên khỏi bảng NAT) và một vòng lặp **Heartbeat mỗi 60 giây (`POST /events/heartbeat`)**.
     - Nhờ kênh WebSocket này đã được **NAT traversal** từ trước (máy trẻ chủ động mở đi ra nên Router nhà trẻ đã lưu mapping IP:Port trong bảng NAT), tin báo của Server đi qua Internet → **Router nhà trẻ** (Router thấy khớp phiên TCP đã mở nên cho gói tin đi vào đúng IP nội bộ của máy trẻ) → tới **OGK-Agent**.
     - *(Trường hợp dự phòng)*: Nếu WebSocket bị rớt mạng hoặc mất tin, tối đa **60 giây** sau, Agent gửi `POST /events/heartbeat` (gửi kèm `policyVersion` cũ) -> Server trả về `policyStale: true` -> Agent biết mình bị cũ.
   - **Bước 4 — Agent tải & lưu chính sách:**
     - Ngay khi nhận chuông WebSocket (trong ~1 giây) hoặc thấy `policyStale: true`, Agent gọi **`GET /policy/agent`** (kèm header `If-None-Match: "<version_cũ>"`).
     - Server trả về JSON chính sách mới (v31) kèm `ETag: "31"`.
     - Agent lưu bản chính sách mới vào **SQLite cục bộ (`C:\ProgramData\OGK-Agent\agent.db`)** (thư mục có ACL chỉ `SYSTEM` và `Administrators` được ghi).
   - **Bước 5 — Thực thi chặn tại máy trẻ:**
     - Khi trẻ mở trình duyệt vào `facebook.com`, Windows gửi truy vấn DNS tới `127.0.0.1:53` -> `DnsProxy` đọc chính sách mới từ bộ nhớ/SQLite -> thấy `facebook.com` nằm trong danh sách chặn -> trả ngay **`NXDOMAIN`** -> trình duyệt báo không tìm thấy trang (`ERR_NAME_NOT_RESOLVED`).
     - Agent đồng thời ghi sự kiện `blocked_domain` vào hàng đợi cục bộ và gửi lên Server qua `POST /events`.

---

## Phần 3: Hướng dẫn bắt gói & phân tích bằng Wireshark

### Câu hỏi: *Muốn kiểm chứng việc chặn web/DNS bằng Wireshark thì cài đặt và bắt như thế nào? Thấy gì trên màn hình?*

**Quy trình thực hiện chuẩn (như thí nghiệm M1 trong báo cáo):**

1. **Chuẩn bị:**
   - Cài **Wireshark** kèm **Npcap** (bắt buộc có Npcap để bắt được giao diện Loopback trên Windows).
   - Mở Wireshark bằng quyền **Run as Administrator**.
   - Trước mỗi lần thử, mở CMD/PowerShell chạy **`ipconfig /flushdns`** để xóa bộ đệm DNS của Windows (nếu không Windows tự lấy từ cache và không sinh ra gói DNS mới).

2. **Chọn Card mạng để bắt (Rất quan trọng):**
   - Phải giữ phím `Ctrl` và chọn bắt **cùng lúc 2 card mạng**:
     1. **`Adapter for loopback traffic capture`**: Bắt luồng nội bộ `127.0.0.1 → 127.0.0.1` (giữa Windows/trình duyệt với DNS Proxy cổng 53 hoặc HTTP Proxy cổng 8899).
     2. **`Wi-Fi` (hoặc `Ethernet`)**: Bắt luồng đi ra mạng ngoài (từ Proxy lên `8.8.8.8:53`, hoặc từ Agent tới `OGK-Server`).

3. **Bộ lọc hiển thị (Display Filter):**
   - Kiểm tra chặn DNS: `dns` hoặc cụ thể hơn: `dns.qry.name contains "example"` (hoặc `"facebook"`).
   - Kiểm tra giao tiếp Agent ↔ Server: `tcp.port == 8000` (hoặc `8443`), `http`, `websocket`.
   - Kiểm tra HTTP Proxy: `tcp.port == 8899`.

4. **Kết quả quan sát được (2 trường hợp đối chứng):**
   - **Trường hợp 1 — Tên miền BỊ CHẶN (`nslookup example.org`):**
     - Trên card **Loopback**: Thấy các cặp gói hỏi và đáp giữa `127.0.0.1` và `127.0.0.1` (cả bản ghi `A` và `AAAA`, khớp `Transaction ID`). Gói trả lời từ Proxy có `Flags: 0x8183`, **`Reply code: No such name (3)` (`NXDOMAIN`)**, `Answer RRs: 0`, kèm 1 bản ghi Authority **SOA `blocked.gioxanh.invalid`** (TTL âm 30 giây), phản hồi cực nhanh (đo được 3,4 ms).
     - Trên card **Wi-Fi**: **Hoàn toàn KHÔNG có gói nào** cho tên miền này đi ra ngoài. Chứng tỏ Proxy đã chặn đứng ngay tại máy trẻ.
   - **Trường hợp 2 — Tên miền ĐƯỢC PHÉP (`nslookup example.com`):**
     - Bước 1 (Loopback): Máy hỏi `127.0.0.1:53`.
     - Bước 2 (Wi-Fi): Proxy gửi gói hỏi từ IP máy trẻ (vd `192.168.10.35`) ra **`8.8.8.8:53`**.
     - Bước 3 (Wi-Fi): `8.8.8.8` trả về `Flags: 0x8180 (No error)` kèm IP thật.
     - Bước 4 (Loopback): Proxy chuyển lại câu trả lời đó cho `127.0.0.1`.

---

## Phần 4: Bộ câu hỏi chuyên sâu về Proxy (DNS Proxy & HTTP/HTTPS Proxy)

### Câu 1. Hệ thống có mấy loại Proxy? Khác nhau thế nào?
**Đáp:** Có 2 loại proxy cục bộ trên máy trẻ:
1. **DNS Proxy (`127.0.0.1:53`, `dns_proxy.py`):** Chạy mặc định khi cài dịch vụ. Hoạt động ở tầng phân giải tên miền (UDP/TCP 53). Chặn theo **tên miền** và ép **SafeSearch**. Không cần cấu hình từng trình duyệt vì mọi app trên Windows đều dùng DNS của card mạng.
2. **HTTP/HTTPS Proxy (`127.0.0.1:8899`, `http_proxy.py`):** Tùy chọn bật bằng `--http-proxy`; người dùng phải tự đặt proxy trong Windows (agent không tự đặt). Hoạt động ở tầng ứng dụng (HTTP). Chặn được theo **đường dẫn (URL path)** với trang `http://`, và chặn theo **tên miền** với trang `https://`.

### Câu 2. Tại sao DNS Proxy phải lắng nghe cả UDP và TCP cổng 53?
**Đáp:** Mặc định DNS dùng **UDP 53** vì truy vấn ngắn, không cần bắt tay 3 bước, tốc độ nhanh. Tuy nhiên, theo chuẩn DNS, nếu gói trả lời lớn hơn 512 byte (hoặc kích thước EDNS0) thì máy chủ đặt cờ **`TC` (Truncated)** để báo gói bị cắt; khi đó máy khách sẽ tự động hỏi lại qua **TCP 53**. Nếu Proxy chỉ mở UDP thì những truy vấn lớn sẽ bị treo hoặc lỗi.

### Câu 3. HTTP Proxy xử lý `http://` và `https://` khác nhau như thế nào?
**Đáp:**
- Với **`http://`** (không mã hóa): Trình duyệt gửi toàn bộ URL dạng `GET http://youtube.com/shorts HTTP/1.1`. Proxy đọc được cả `host` lẫn `path`, gọi hàm `path_blocked()` để kiểm tra ranh giới `/` (chặn `/shorts` và `/shorts/123` nhưng không chặn nhầm `/shortsfan`).
- Với **`https://`** (có mã hóa TLS): Trình duyệt chỉ gửi yêu cầu tạo đường hầm **`CONNECT youtube.com:443 HTTP/1.1`**. Proxy chỉ thấy được **tên miền (`youtube.com`)** và cổng `443`, sau đó nối ống (`_pipe`) dữ liệu mã hóa giữa trình duyệt và máy chủ web. Do đó với HTTPS chỉ chặn được theo tên miền, không đọc được đường dẫn con.

### Câu 4. Tại sao nhóm KHÔNG làm MITM Proxy (cài chứng chỉ gốc giả để giải mã HTTPS và chặn URL con như `youtube.com/shorts`)?
**Đáp:** Vì 2 lý do lớn:
1. **Vi phạm Quy định 4 (Đạo đức & Minh bạch):** Giải mã HTTPS cho phép phần mềm đọc trộm toàn bộ mật khẩu, tin nhắn, lịch sử duyệt web chi tiết của trẻ — vượt quá dữ liệu tối thiểu đã công bố và đồng thuận.
2. **Rủi ro bảo mật nghiêm trọng:** Việc cài một Root CA tự ký vào máy tính tạo ra lỗ hổng bảo mật lớn nếu khóa bí mật bị lộ hoặc bị khai thác bởi phần mềm khác trên máy.

### Câu 5. Vì sao không dùng `endsWith()` đơn thuần để chặn tên miền con?
**Đáp:** Nếu chỉ dùng `domain.endsWith("x.com")` mà không có dấu chấm phía trước, khi phụ huynh chặn `x.com` thì các trang hợp lệ như `box.com`, `netflix.com` cũng bị chặn nhầm (**dương tính giả**). Cách đúng trong mã (`domain_filter.py`, `schemas.py`, `selectors.ts`) là khớp theo **ranh giới nhãn**: `name == rule or name.endswith("." + rule)`.

### Câu 6. Lỗi `WinError 10054` trên UDP socket của Windows là gì và nhóm đã xử lý thế nào?
**Đáp:** Trên Windows, khi DNS Proxy gửi gói UDP trả lời cho một tiến trình đã đóng cổng (ví dụ `nslookup` bị timeout và thoát), hệ điều hành nhận về ICMP "Port Unreachable" và đánh dấu lỗi **`WSAECONNRESET` (10054)** cho lần `recvfrom()` tiếp theo của socket UDP. Trong `asyncio` (ProactorEventLoop trên Python 3.12), lỗi này làm **ngừng nhận gói UDP vĩnh viễn**, khiến cả máy mất mạng.
Nhóm đã sửa bằng 2 cách (`dns_proxy.py`):
1. Gọi `WSAIoctl` với mã **`SIO_UDP_CONNRESET` (`0x9800000C`)** để tắt báo lỗi 10054 giả trên socket UDP.
2. Thêm **Watchdog** tự kiểm tra sức khỏe mỗi 10 giây bằng cách tự hỏi tên `ogk-selftest.invalid`. Nếu socket hỏng sẽ tự đóng và mở lại; nếu mở lại 3 lần liên tiếp vẫn hỏng thì **tự động trả DNS card mạng về như cũ** để máy trẻ không bị mất mạng.

### Câu 7. Tại sao đã thêm tên miền vào danh sách chặn nhưng tab trình duyệt đang mở vẫn vào được?
**Đáp:** Chắc chắn là DNS chỉ chặn *kết nối mới*. Báo cáo M1 nêu 3 nguyên nhân **nhiều khả năng** (nhóm suy luận từ dấu vết trong hồ sơ trình duyệt, **chưa kiểm chứng từ bên trong trình duyệt**; cách thử đúng là cửa sổ ẩn danh mới hoặc `chrome://net-internals` → Clear host cache + Flush socket pools):
1. **DNS Cache** của Windows hoặc bộ đệm DNS riêng của trình duyệt (`chrome://net-internals/#dns`) vẫn giữ IP cũ chưa hết TTL.
2. **Service Worker** (ví dụ `www.youtube.com` đã lưu khung trang offline trong bộ nhớ cục bộ của trình duyệt).
3. **Kết nối TCP / HTTP/2 đang mở sẵn (Socket Pool / Connection Reuse):** DNS chỉ chặn việc phân giải để tạo *kết nối mới*, còn kết nối HTTPS đang giữ mở sẵn hoặc dùng chung chứng chỉ/IP trên HTTP/2 vẫn truyền dữ liệu được cho tới khi đóng tab hoặc xóa socket pool.

---

## Phần 5: Câu hỏi vấn đáp riêng cho từng thành viên (A, B, C)

*(Phân công theo `docs/phan-cong/00-tong-quan.md`)*

### Nhóm câu hỏi cho Thành viên A — Cài đặt, Windows Service, Tường lửa & Wireshark (F2.6, F2.7, M1)

1. **Hỏi:** *Tại sao `OGK-Agent` phải tách làm 2 tiến trình (Windows Service chạy quyền `SYSTEM` và Tray UI chạy quyền user thường)? Hai bên nói chuyện với nhau bằng gì?*
   - **Đáp:** Service chạy dưới quyền `SYSTEM` để mở được cổng đặc quyền `53`, sửa DNS card mạng, áp dụng ACL bảo vệ `agent.db` (trẻ dùng tài khoản Standard User không thể `sc stop` hay sửa file cấu hình/xóa token). Tuy nhiên Service trên Windows chạy ở Session 0 nên không vẽ giao diện lên màn hình người dùng được; do đó cần Tray UI chạy ở Session của user. Hai bên giao tiếp qua **Local API (`127.0.0.1:<port>`, `local_api.py`)** có mã bí mật trong `local_api.json`, chặn header `Origin` và kiểm tra `Host` để chống DNS rebinding và ngăn trang web độc gọi lén.

2. **Hỏi:** *Nếu trẻ vào Control Panel đổi DNS của Wi-Fi sang `8.8.8.8` hoặc dùng `nslookup example.org 8.8.8.8` thì có vượt được không?*
   - **Đáp:** Không, với điều kiện tài khoản của trẻ là **Standard User** (quyền tiêu chuẩn):
     - Trẻ đổi DNS card mạng bằng `Set-DnsClientServerAddress` hay Control Panel sẽ bị Windows từ chối (`PermissionDenied` / `Access is denied`).
     - Nếu một chương trình của trẻ tự gửi gói DNS thẳng tới `8.8.8.8:53`, **3 luật tường lửa Outbound** (`GioXanh-DNS-UDP`, `GioXanh-DNS-TCP`, `GioXanh-DoT`) áp cho nhóm `Interactive Users` sẽ chặn đứng gói tin tại cổng 53/853 (`DNS request timed out`).
     - Còn nếu trẻ bật DoH trong trình duyệt, chính sách hệ thống (`DnsOverHttpsMode = off`) khóa công tắc DoH lại và proxy chặn 20 tên miền DoH phổ biến.

3. **Hỏi:** *Khi máy trẻ đổi từ Wi-Fi nhà sang Wi-Fi quán cà phê, DHCP cấp DNS mới thì bộ lọc có bị vô hiệu hóa không?*
   - **Đáp:** Trước đây bị, nhưng đã sửa bằng **`DnsKeeper` (`system_dns.py`)**: cứ 15 giây kiểm tra DNS của các card mạng; nếu thấy card nào không còn trỏ về `127.0.0.1` (do đổi mạng), nó tự trỏ lại về `127.0.0.1` và cập nhật DNS mà mạng mới vừa cấp lên làm DNS thượng nguồn cho Proxy.

4. **Hỏi:** *Trình bày cách bạn bắt Wireshark chứng minh DNS Proxy chặn thật (M1).*
   - **Đáp:** Chạy Wireshark quyền Admin với Npcap, chọn bắt song song **Loopback** và **Wi-Fi**, chạy `ipconfig /flushdns`, lọc `dns.qry.name contains "example"`. Với `example.org` (bị chặn), chỉ thấy gói hỏi/đáp `127.0.0.1 → 127.0.0.1` trên Loopback trả về `No such name (3)` kèm SOA `blocked.gioxanh.invalid`, không có gói nào trên Wi-Fi. Với `example.com` (cho phép), thấy luồng đi từ Loopback → Wi-Fi ra `8.8.8.8:53` → trả về Loopback.

---

### Nhóm câu hỏi cho Thành viên B — Đo đạc sai số & Thử nghiệm vượt rào (F1.3, M3)

1. **Hỏi:** *Bạn đã thử vượt rào bằng VPN (Cloudflare WARP) chưa? Kết quả thế nào và tại sao lại vượt được?*
   - **Đáp:** Đã thử thật với **Cloudflare WARP** (M3). Kết quả là **vượt được phần chặn tên miền**: `facebook.com` (đang bị chặn) mở được.
   - **Nguyên nhân:** Dịch vụ `CloudflareWARP` (`warp-svc.exe`) chạy dưới quyền **`LocalSystem`**, tự đổi DNS của card mạng sang `127.0.2.2` và đẩy toàn bộ lưu lượng (kể cả DNS) vào đường hầm mã hóa đi ra ngoài. Luật tường lửa cổng 53/853 chỉ áp dụng cho tiến trình của người dùng đăng nhập (`Interactive Users`), không chặn được dịch vụ `LocalSystem`.
   - **Phần vẫn có tác dụng:** Đếm giờ dùng máy, quota, khóa màn hình, chặn ứng dụng vẫn hoạt động bình thường vì không phụ thuộc DNS; và sau ~20 giây trên web phụ huynh hiện nhật ký *"Phát hiện ứng dụng mới: cloudflare warp"*.
   - **Nói thẳng những gì chưa rõ / chưa thử:** (1) `DnsKeeper` lẽ ra phải trỏ DNS về lại `127.0.0.1` sau tối đa 15 giây nhưng lúc kiểm DNS vẫn là của WARP — chưa biết agent trỏ lại rồi bị WARP ghi đè hay không chạy bước này (chưa đọc được `service.log`); (2) chưa thử bằng tài khoản tiêu chuẩn `phuc` (cài WARP cần quyền quản trị; bấm Connect khi đã cài sẵn có cần quyền quản trị hay không là **suy ra, chưa thử**); (3) chưa thử chặn ứng dụng `cloudflare warp` từ web phụ huynh.
   - **Vì sao chấp nhận:** Đây là giới hạn của lọc DNS. Chặn mọi VPN hay giải mã TLS là kiểm soát toàn bộ mạng của máy, vượt mục đích đã công bố (Quy định 4). Lớp đối phó: trẻ là người dùng tiêu chuẩn thì không cài được VPN mới; phụ huynh thấy ứng dụng mới sau ~20 giây; giới hạn thời gian vẫn áp dụng.

2. **Hỏi:** *Khi khởi động máy vào Safe Mode with Networking, Agent có chạy không? Vì sao nhóm không cấu hình cho Agent chạy cả trong Safe Mode?*
   - **Đáp:** Đã thử thật (M3): trong Safe Mode, dịch vụ `GioXanhAgent` ở trạng thái **`STOPPED` (mã thoát 1084)** vì không đăng ký khóa `SafeBoot`. (Tuy nhiên trên máy thử, driver Wi-Fi cũng không được nạp trong Safe Mode nên máy không có mạng).
   - **Lý do cố ý không chạy trong Safe Mode:** Safe Mode là đường hợp pháp để quản trị viên sửa máy hoặc gỡ phần mềm khi gặp sự cố. Nếu ép dịch vụ chạy cả trong Safe Mode sẽ biến thành hành vi **chống gỡ cài đặt (anti-tamper)**, vi phạm **Quy định 4 (minh bạch & đồng thuận)**. Biện pháp đúng là giữ tài khoản trẻ ở quyền Standard User (vào Safe Mode cần mật khẩu tài khoản Administrator).

3. **Hỏi:** *Nếu trẻ chỉnh đồng hồ hệ thống Windows lùi lại hoặc tiến tới để gian lận giờ dùng máy/giờ ngủ thì Agent chống thế nào?*
   - **Đáp:** Agent không tin hoàn toàn vào đồng hồ máy (`time.time()`):
     - Đếm giờ sử dụng dựa trên đồng hồ đơn điệu (**`time.monotonic()`**, `clock.py`) nên chỉnh giờ hệ thống không làm giảm số phút đã dùng.
     - Sau mỗi heartbeat, agent đối chiếu giờ máy với trường **`serverTime`** trong phản hồi của Server, cộng nửa thời gian đi về (cách của Cristian, hàm `align_with_server`). Lệch quá 60 giây thì ghi sự kiện, phụ huynh thấy dòng nhật ký *"Giờ máy bị đổi"*. Cách này bắt được cả trường hợp đổi giờ **lúc agent đang tắt**.
     - Hạn chính sách (`policy_grace_days = 7`) tính theo giờ thật nên chỉnh đồng hồ không làm hết hạn sớm.
     - **Đã đo trên hai máy thật (T9, 30/11):** lùi giờ 40 phút khi agent chạy → phát hiện, dashboard ghi sau 42 giây; tiến 2 giờ khi agent tắt → phát hiện ở heartbeat đầu (61 giây); qua nửa đêm quota không bị làm mới. **Nói thẳng:** lùi 40 phút chứ chưa phải 3 giờ như đề, vì chứng chỉ CA mới tạo nên lùi quá 45 phút thì TLS lỗi.

4. **Hỏi:** *Nếu tắt ngang tiến trình `GioXanhAgent` (`taskkill /F`), chuyện gì xảy ra với máy trẻ?*
   - **Đáp:** Theo đo đạc M5: Windows **Service Recovery** sẽ tự khởi động lại dịch vụ sau **5 giây** ở lần hỏng thứ 1 và 2, và **60 giây** ở lần hỏng thứ 3 (mất mạng tạm thời ~63 giây ở lần thứ 3 vì DNS card mạng vẫn đang trỏ vào `127.0.0.1` trong khi Proxy đang tắt). Lưu ý: trẻ dùng Standard User không có quyền `taskkill` tiến trình `SYSTEM`. Đo lại trên hai máy thật (T8): dịch vụ chạy lại sau 5,24 s và 5,08 s, DNS proxy trả lời lại sau 6,56 s và 6,53 s, dashboard không báo ngoại tuyến. **Chưa thử** tài khoản trẻ tắt dịch vụ trong Task Manager (trên một máy đã thử `sc.exe stop` bằng tài khoản `phuc`: bị từ chối).

5. **Hỏi:** *Đếm giờ chính xác đến đâu? Nhóm đã kiểm chứng chưa (F1.3)?*
   - **Đáp:** Đề cho phép sai số ±30 giây mỗi giờ. Đo bằng `agent/tools/do_sai_so_gio.py` trong một giờ chơi Roblox liên tục: sai số **+0,2 giây/giờ**. **Nói thẳng:** mới đo **một lần**; nên đo thêm một lần có bấm đồng hồ điện thoại song song. Lúc khóa màn hình thì không tính giờ; đếm bằng `time.monotonic()` nên không phụ thuộc đồng hồ hệ thống.

---

### Nhóm câu hỏi cho Thành viên C — Server, Web Dashboard, Bảo mật & Minh bạch/Đồng thuận (F3.5, F5.8)

1. **Hỏi:** *App này khác gì phần mềm gián điệp (Spyware / Parental Control chạy ẩn)? Các ràng buộc nào được cài thẳng vào code?*
   - **Đáp:** Tuân thủ **Quy định 4 (Minh bạch & Đồng thuận)**:
     1. **Ghép nối đồng thuận 2 bên (`/enroll`):** Phải có sự đồng ý của phụ huynh và trẻ tự xác nhận/gõ `"đồng ý"` mới cấp token thiết bị.
     2. **Luôn hiển thị (Không chạy ẩn):** Tray UI luôn hiện ở khay hệ thống; nếu Tray tắt quá 60 giây, Agent tự tạm dừng đếm và gỡ chặn (`F5.9`).
     3. **Màn hình minh bạch (`/transparency`):** Trẻ xem được **đúng nguồn dữ liệu** (`build_dashboard`) mà phụ huynh xem, kể cả danh sách các lần phụ huynh mở xem báo cáo (`/audit/views`).
     4. **Dữ liệu tối thiểu:** Chỉ thu thập tên tiến trình ứng dụng, tên miền (không lưu URL đầy đủ với HTTPS, không keylogger, không chụp màn hình, không camera/micro). Dữ liệu tự xóa sau 90 ngày.
     5. **Quyền thu hồi / tự gỡ:** Trẻ gửi yêu cầu thu hồi thì phụ huynh chỉ có nút `confirm-revoke` (không có nút từ chối, API `reject` trả 409), hoặc trẻ bấm tự gỡ (`POST /devices/self/uninstall` trả `204`, máy ngừng được quản lý ngay, không cần phụ huynh đồng ý). Sau đó mọi lần gọi tiếp của máy đó bị Server trả `403`, Agent ngừng ghi và xóa sạch dữ liệu cục bộ.

2. **Hỏi:** *Tại sao phụ huynh dùng Cookie phiên `HttpOnly` kèm `X-CSRF-Token`, còn Agent dùng JWT 15 phút + Refresh Token?*
   - **Đáp:**
     - **Web phụ huynh:** Dùng `ogk_session` cookie với cờ **`HttpOnly`** để mã JavaScript (nếu dính XSS) không đọc trộm được token (an toàn hơn lưu `localStorage`). Vì trình duyệt tự động gửi cookie nên dễ bị tấn công CSRF, do đó mọi request ghi dữ liệu (POST/PUT/DELETE) bắt buộc gửi kèm header **`X-CSRF-Token`**.
     - **Agent trên máy trẻ:** Không chạy trong trình duyệt nên dùng cặp **Access Token (JWT sống 15 phút)** + **Refresh Token** (chỉ lưu bản băm SHA-256 trên Server, lưu trong `agent.db` có ACL + DPAPI ở máy trẻ). Nếu Access Token bị lộ chỉ dùng được tối đa 15 phút; khi thu hồi máy, Server từ chối `refresh` ngay lập tức.

3. **Hỏi:** *Giải thích cơ chế chống đếm trùng (Idempotency) và "Xóa trước, gửi sau" khi mất mạng có mạng lại?*
   - **Đáp:**
     - **Chống đếm trùng (`POST /events`):** Khi mất mạng, Agent vẫn đếm giờ và lưu vào hàng đợi `outbox` trong SQLite, mỗi sự kiện gắn một mã duy nhất do Agent tự sinh (**`client_event_id`**). Khi gửi bù lên Server, nếu mạng đứt giữa chừng khiến Agent gửi lại lô cũ, Server có ràng buộc `UNIQUE (device_id, client_event_id)` nên tự động bỏ qua bản ghi trùng, không bao giờ cộng phút hai lần.
     - **Xóa trước, gửi sau:** Khi phụ huynh bấm "Xóa toàn bộ dữ liệu" (`delete-data`), Agent phải thực hiện lệnh xóa hàng đợi `outbox` **trước** bước đẩy sự kiện lên Server, tránh việc dữ liệu cũ còn kẹt trong hàng đợi bị gửi bù lên làm dữ liệu "sống lại" trên Server.

4. **Hỏi:** *Chứng chỉ TLS trong mạng LAN hoạt động thế nào để chống giả mạo Server?*
   - **Đáp:** Agent **không cho phép ghép nối qua `http://`** tới máy khác (chỉ trừ `127.0.0.1` lúc dev). Khi ghép nối qua `https://`, Agent hỗ trợ **ghim chứng chỉ (Certificate Pinning)** qua `--ca ca.pem` (CA gia đình) hoặc `--fingerprint` (SHA-256). Mọi kết nối HTTPS và WSS sau đó chỉ tin đúng chứng chỉ/CA đã ghim, tối thiểu TLS 1.2; nếu có máy chủ giả mạo đứng giữa (MITM), bắt tay TLS bị ngắt ngay trước khi gửi token.

5. **Hỏi:** *`PRIVACY.md` (F3.5) gồm những gì? Trẻ đọc được không?*
   - **Đáp:** `docs/PRIVACY.md` có **bảng dữ liệu** (thu gì, mục đích, thời hạn giữ, ai xem được) và một **bản dành cho trẻ** ở mục 7 bằng lời dễ hiểu, khớp màn Chính sách bản 1.2 trong app (nội dung gốc ở `web/src/content/policy.ts`). Nhóm đã duyệt 27/11. Những chỗ chưa khớp hoàn toàn được nêu thẳng ở mục 6 của file, không giấu. **Còn thiếu:** email liên hệ ở cuối mục 7.

6. **Hỏi:** *Mô hình mối đe dọa (F5.8) có những gì? Kể vài mối đe dọa.*
   - **Đáp:** `docs/THREATMODEL.md` dùng **STRIDE** (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege), gồm **19 mối** (đề yêu cầu ≥ 8), kèm checklist ASVS. Có hai kịch bản đề bắt buộc: **"chính trẻ là người tấn công"** (đổi DNS, tắt dịch vụ, chỉnh đồng hồ, dùng VPN, Safe Mode) và **"bị lạm dụng để theo dõi người lớn"** (stalkerware). Cách chặn dạng stalkerware nằm ở thiết kế: biểu tượng luôn hiện, hai bên cùng đồng ý, trẻ xem lại được đúng dữ liệu phụ huynh xem, trẻ tự gỡ được. Các chỗ chưa đạt (ví dụ mật khẩu 12 ký tự) được ghi thẳng trong file.

---

## Phần 6: Câu hỏi chung thầy có thể hỏi bất kỳ ai & số liệu cần nhớ

*(Thầy có thể hỏi bất kỳ thành viên nào, nên ai cũng cần trả lời được các câu này. Chi tiết đầy đủ ở `docs/ra-soat/05-van-dap.md`.)*

### 6.1. Câu hỏi dễ gặp

| Ưu tiên | Câu hỏi | Ý trả lời chính |
|---|---|---|
| Cao | Điểm yếu lớn nhất của hệ thống? | VPN/WARP vượt được lọc DNS; Safe Mode tắt agent; tài khoản quản trị tắt được mọi thứ; kết nối đã mở sẵn vẫn vào được. Lọc DNS là **nâng chi phí**, không phải ranh giới an ninh tuyệt đối. |
| Cao | Vì sao không chặn trẻ gỡ app, không chạy cả trong Safe Mode? | Quy định 4 cấm chống gỡ cài đặt. Trẻ dùng tài khoản tiêu chuẩn thì không tự vào Safe Mode được (cần mật khẩu quản trị). |
| Cao | Hết quota thì khóa máy thế nào? | Có 60 giây ân hạn rồi `LockWorkStation`. Chặn ứng dụng: `WM_CLOSE`, quá 5 giây thì `TerminateProcess`; nhận ứng dụng bằng SHA-256 của tệp. Không bao giờ đóng Explorer, Task Manager, màn hình khóa, terminal hay chính Giờ Xanh. Chỉ chặn thật khi chạy `--enforce`. |
| Cao | Nhóm đã thử trên máy thật hay chỉ chạy test? | Đã thử trên Windows 11 thật (23–27/11, một máy) và hai máy qua LAN (30/11). Nói rõ phần **chưa** thử (xem 6.3). |
| Cao | Làm sao chứng minh không đếm trùng khi mất mạng? | `client_event_id` + ràng buộc `UNIQUE (device_id, client_event_id)`; đã đo: tắt Wi-Fi 602,7 s, máy chủ nhận đúng 600 s, không trùng. |
| Trung bình | Hai máy của cùng một trẻ có dùng chung quota không? | Có (T11): máy A báo 180 s lên, máy B thấy đúng 180 s, không đếm trùng; trễ cập nhật tối đa một nhịp heartbeat (60 s). |
| Trung bình | Mã ghép nối và đồng thuận hoạt động thế nào? | Mã 8 ký tự, hết hạn sau 10 phút; phụ huynh đồng ý trước, trẻ đọc rồi **tự gõ "đồng ý"** mới có token. |
| Trung bình | Thu thập gì, giữ bao lâu, luật nào liên quan? | Chỉ tên tiến trình và tên miền (không phím, ảnh màn hình, camera/micro, URL đầy đủ của HTTPS). Tự xóa sau 90 ngày, có nút "Xóa toàn bộ dữ liệu". Nghị định 13/2023 về dữ liệu cá nhân của trẻ em. |
| Trung bình | So sánh `hosts` / DNS proxy / HTTP proxy / WFP, vì sao chọn DNS proxy? | Câu 47 trong `05-van-dap.md`: DNS proxy bao phủ mọi ứng dụng mà không cần cấu hình từng trình duyệt và không giải mã HTTPS. |
| Trung bình | Em có hiểu mã không, AI viết bao nhiêu? | Câu 89 trong `05-van-dap.md` và `docs/AI_USAGE.md`. Chuẩn bị chỉ được **file và tên hàm** khi thầy hỏi về mã. |
| Thấp | Có bao nhiêu test? | **894** (web 229, máy chủ 227, agent 438, trong đó 25 kịch bản e2e). |

### 6.2. Số liệu đo cần nhớ

| Chỉ tiêu | Số đo | Yêu cầu / ghi chú | Nguồn |
|---|---|---|---|
| Sai số đếm giờ (F1.3) | +0,2 giây/giờ | ±30 giây/giờ; đo một lần | `01-doi-chieu-yeu-cau.md` |
| Độ trễ áp dụng chính sách qua LAN (T5) | p50 0,49 s · p95 0,69 s · max 0,88 s (n = 30) | dưới 5 giây; Wi-Fi, có chuông WebSocket | `m4_policy_latency_lan.json` |
| Lệnh khẩn qua LAN (T4) | 0,46–0,79 s (15 lệnh, đều "đã áp dụng") | dưới 5 giây; chưa xác nhận bằng mắt màn hình máy trẻ có khóa | `p3_lenh_khan_lan.json` |
| Ngoại tuyến (T3) | 182 s kể từ nhịp tim cuối | ngưỡng 180 s | — |
| Mất mạng thật (T6) | 602,7 s; máy chủ nhận đúng 600 s; nhịp tim đầu sau khi có mạng lại: 24,7 s | không đếm trùng | `m5_A_mat_mang_that.json` |
| Máy chủ ngừng 90 s (T7) | nhịp tim đầu sau 3,5 s; chuông nối lại sau 32,6 s | agent lùi dần khi thử lại | `m5_hai_may_that.json` |
| Agent bị kết thúc (T8) | chạy lại sau ~5,1–5,2 s; DNS trả lời lại sau ~6,5 s | lần hỏng thứ 3 trên một máy: 60 s, mất DNS 63 s | `m5_hai_may_that.json` |
| Chặn thật (T10) | tên miền NXDOMAIN sau ~1,5 s; Notepad bị đóng sau 4,07 s | 69/69 tên đúng kỳ vọng | `m1_f2_chan_that_hai_may.json` |
| DNS proxy trả lời khi chặn | 3,4 ms | phần proxy tự xử lý khi cho phép: ~1 ms | M1 |

### 6.3. Những điều phải nói thẳng là **chưa làm / chưa thử**

- Khóa máy thật khi hết quota trên máy trẻ (chưa đo được vì đã có +75 phút bonus từ T4); chưa thử giờ ngủ và luồng xin thêm giờ trên máy thật.
- Tài khoản trẻ (tiêu chuẩn) tắt dịch vụ trong Task Manager; WARP và Safe Mode mới thử trên tài khoản quản trị.
- Chỉnh đồng hồ lùi 3 giờ như đề (mới lùi 40 phút).
- Mất mạng 1–2 giờ; đo sai số giờ lần hai bằng đồng hồ điện thoại.
- Dashboard trên điện thoại qua LAN (T13) và minh bạch/thu hồi/tự gỡ qua mạng (T12) chưa làm trong đợt hai máy; hết hạn chính sách sau 7 ngày chỉ dựa vào test tự động.
- Còn người điền: tên, MSSV, phần trăm đóng góp, email liên hệ; quay video.
