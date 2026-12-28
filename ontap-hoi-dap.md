# Ôn vấn đáp — Giờ Xanh (OpenGuard Kids)

> Soạn lại từ `ontap.md` thành các câu hỏi nhỏ, gom theo chủ đề. Thầy hỏi ngẫu nhiên nên **ai cũng phải trả lời được mọi câu**.
> Cách ôn: che phần **Đáp**, tự trả lời thành tiếng, rồi mới đọc đáp án.

---

## Phần 1 — Hệ thống có gì, chạy server gì, cổng nào

### Câu 1. Hệ thống của nhóm gồm mấy phần, chạy trên những máy nào?
**Đáp:** Ba phần trên ba vai trò:
- **Máy phụ huynh:** Web Dashboard (`web/`) để đặt quota, lịch tuần, danh sách chặn, duyệt yêu cầu, xem báo cáo.
- **Máy chủ:** OGK-Server (`server/`) lưu dữ liệu, xác thực, phát chính sách, nhận sự kiện.
- **Máy trẻ:** OGK-Agent (`agent/`), gồm dịch vụ Windows `GioXanhAgent` (quyền SYSTEM) và Tray UI (quyền người dùng).

Phụ huynh và máy trẻ **không nói chuyện trực tiếp**, mọi thứ đi qua máy chủ.

### Câu 2. Server viết bằng gì, chạy bằng gì, lưu dữ liệu ở đâu?
**Đáp:** **FastAPI**, chạy bằng **Uvicorn**, lưu vào **SQLite** chế độ **WAL**.

### Câu 3. Server chạy cổng nào, giao thức gì?
**Đáp:**
- Lúc dev: `127.0.0.1:8000`.
- Thử trong LAN: `0.0.0.0:8443`.
- Lên VPS: `443`.

Giao thức **HTTPS (TLS ≥ 1.2)** cho API và **WebSocket `wss://`** để gửi "chuông" báo có việc mới cho agent.

### Câu 4. Còn web dashboard của phụ huynh?
**Đáp:** **React 19 + Vite + TypeScript**, lúc dev chạy ở `localhost:5173`. Trình duyệt phụ huynh gọi máy chủ qua HTTPS.

### Câu 5. Trên máy trẻ có những thành phần nào, mở cổng nào?
**Đáp:**

| Thành phần | Địa chỉ : cổng | Giao thức | Việc |
|---|---|---|---|
| DNS proxy (`dns_proxy.py`) | `127.0.0.1:53` và `[::1]:53` | UDP 53 + TCP 53 | Chặn tên miền, ép SafeSearch, chuyển tiếp tên hợp lệ |
| HTTP/HTTPS proxy (`http_proxy.py`), **tùy chọn** | `127.0.0.1:8899` | TCP (HTTP và `CONNECT`) | Chặn theo đường dẫn với `http://`, theo tên với `https://` |
| Local API (`local_api.py`) | `127.0.0.1:<cổng động>` (ghi trong `local_api.json`) | HTTP nội bộ + mã bí mật | Cầu nối Tray ↔ dịch vụ |
| Tray UI | không mở cổng | gọi Local API | Hiện biểu tượng, đồng hồ, màn minh bạch, thu hồi/gỡ |

### Câu 6. Máy trẻ kết nối ra ngoài những đâu?
**Đáp:**
- **Agent → OGK-Server** cổng `8443`/`443`, HTTPS + WSS, do agent **tự mở ra** (nên đi xuyên NAT được); heartbeat mỗi 60 giây, nhận chuông, tải chính sách, gửi sự kiện.
- **Agent → DNS thượng nguồn** cổng `53` (UDP/TCP); **chỉ tài khoản SYSTEM** (tức agent) hỏi ra ngoài được.
- **Tường lửa Windows** có 3 luật Outbound Block (UDP 53, TCP 53, TCP 853) chặn tiến trình của người dùng đăng nhập gọi DNS thẳng ra ngoài.

### Câu 7. Vì sao agent phải tách hai tiến trình (dịch vụ SYSTEM và Tray)? Hai bên nói chuyện bằng gì?
**Đáp:**
- **Dịch vụ chạy SYSTEM** để mở được cổng đặc quyền `53`, sửa DNS card mạng, đặt ACL bảo vệ `agent.db`. Trẻ dùng tài khoản Standard User nên không `sc stop` hay sửa/xóa cấu hình và token được.
- Nhưng dịch vụ chạy ở **Session 0**, không vẽ giao diện lên màn hình người dùng được → cần **Tray UI** chạy trong phiên của trẻ.
- Hai bên nói chuyện qua **Local API** `127.0.0.1:<cổng>` có **mã bí mật** trong `local_api.json`; chặn header `Origin` và kiểm tra `Host` để chống DNS rebinding, không cho trang web độc gọi lén.

---

## Phần 2 — Chặn web bằng gì (tổng quát)

### Câu 8. Nhóm chặn website bằng cách nào?
**Đáp:** Bốn lớp phối hợp, **không giải mã HTTPS**:

| Lớp | Cơ chế | Chặn được | Không chặn được |
|---|---|---|---|
| 1 | DNS proxy trả `NXDOMAIN` | Tên miền và mọi tên con | Kết nối đã mở sẵn, VPN |
| 2 | Tường lửa + tắt DoH + DnsKeeper | Đường vòng DNS (`8.8.8.8`, DoT, DoH) | Dịch vụ chạy LocalSystem như WARP |
| 3 | HTTP proxy `:8899` (tùy chọn) | Đường dẫn của `http://` | Đường dẫn của `https://` (cố ý không giải mã) |
| 4 | SafeSearch bằng `CNAME` | Google, Bing, YouTube, DuckDuckGo | Công cụ tìm kiếm không có cơ chế này |

### Câu 9. Có nhiều cách chặn (tệp `hosts`, DNS proxy, HTTP proxy, WFP), sao lại chọn DNS proxy làm chính?
**Đáp:** Vì cân bằng tốt nhất:
- `hosts`: chỉ khớp tên chính xác, không có tên miền con, quản trị sửa là xong.
- HTTP proxy: chính xác với HTTP, nhưng HTTPS chỉ thấy tên (muốn hơn phải giả chứng chỉ → xâm phạm riêng tư); ứng dụng không theo proxy hệ thống thì lọt.
- WFP: lọc theo IP/cổng/tiến trình, không biết tên miền, làm khó.
- **DNS proxy:** chặn theo tên **và mọi tên con**, áp cho **mọi ứng dụng** không cần cấu hình từng trình duyệt, chạy với HTTPS mà **không giải mã**, còn ghi được tên miền để báo cáo.

Số đo M2: trên 90 tên miền, khớp kiểu `hosts` chặn đúng 30/50, khớp theo ranh giới nhãn chặn đúng 50/50 và không chặn nhầm tên nào trong 40 tên cần cho phép.

---

## Phần 3 — Lớp 1: DNS proxy

### Câu 10. Làm sao mọi truy vấn DNS trên máy trẻ đi qua proxy của nhóm?
**Đáp:** Khi cài dịch vụ bằng `install-service --enforce`, agent trỏ DNS của card mạng (Wi-Fi/Ethernet) về `127.0.0.1` và `[::1]`. Từ đó mọi truy vấn của trình duyệt và ứng dụng đều tới `DnsProxy`.

### Câu 11. Proxy so tên miền với danh sách chặn thế nào?
**Đáp:** `DomainFilter` khớp theo **ranh giới nhãn (dấu chấm)**: chặn nếu `tên == mục_chặn` hoặc `tên.endswith("." + mục_chặn)`. Chặn `facebook.com` thì chặn luôn `www.facebook.com`, `m.facebook.com`.

### Câu 12. Sao không dùng `endsWith("x.com")` cho gọn?
**Đáp:** Vì sẽ chặn nhầm (dương tính giả): chặn `x.com` thì `box.com`, `netflix.com` cũng dính. Phải có dấu chấm phía trước. Cách đúng nằm ở `domain_filter.py`, `schemas.py`, `selectors.ts`.

### Câu 13. Tên bị chặn thì proxy trả về gì?
**Đáp:** Proxy **không hỏi ra ngoài**, tự trả gói **`NXDOMAIN` (RCODE = 3)** kèm bản ghi SOA `blocked.gioxanh.invalid` có **Negative TTL = 30 giây**. Áp dụng như nhau cho truy vấn `A`, `AAAA` và `HTTPS` (type 65).

### Câu 14. Sao TTL âm chỉ để 30 giây?
**Đáp:** Để khi phụ huynh **bỏ chặn** thì máy trẻ vào lại được nhanh, không bị cache "không tồn tại" giữ quá lâu.

### Câu 15. Tên được phép thì sao?
**Đáp:** Proxy chuyển tiếp truy vấn lên DNS thượng nguồn (ví dụ `8.8.8.8` hoặc DNS của router) rồi trả kết quả lại.

### Câu 16. Sao proxy phải nghe cả UDP lẫn TCP cổng 53?
**Đáp:** DNS thường dùng **UDP 53** vì nhanh, không bắt tay. Nhưng khi câu trả lời lớn hơn 512 byte (hoặc kích thước EDNS0), máy chủ đặt cờ **`TC` (Truncated)** và máy khách hỏi lại qua **TCP 53**. Chỉ mở UDP thì các truy vấn lớn sẽ treo hoặc lỗi.

### Câu 17. Lỗi `WinError 10054` trên socket UDP là gì, nhóm xử lý thế nào?
**Đáp:**
- **Nguyên nhân:** proxy gửi gói trả lời cho một tiến trình đã đóng cổng (ví dụ `nslookup` hết giờ chờ rồi thoát) → Windows nhận ICMP "Port Unreachable" và báo **`WSAECONNRESET` (10054)** ở lần `recvfrom()` sau. Với `asyncio` (ProactorEventLoop, Python 3.12) lỗi này làm socket **ngừng nhận UDP luôn** → cả máy mất mạng.
- **Cách sửa** (`dns_proxy.py`):
  1. Gọi `WSAIoctl` với **`SIO_UDP_CONNRESET` (`0x9800000C`)** để tắt báo lỗi giả này.
  2. **Watchdog** mỗi 10 giây tự hỏi tên `ogk-selftest.invalid`; hỏng thì đóng mở lại socket; mở lại 3 lần liên tiếp vẫn hỏng thì **trả DNS card mạng về như cũ** để trẻ không mất mạng.

---

## Phần 4 — Lớp 2: Chống vượt rào DNS

### Câu 18. Trẻ vào Control Panel đổi DNS Wi-Fi sang `8.8.8.8` thì sao?
**Đáp:** Nếu trẻ là **Standard User** thì Windows từ chối (`Access is denied` / `PermissionDenied`), dù đổi bằng Control Panel hay `Set-DnsClientServerAddress`.

### Câu 19. Không đổi DNS card mà gõ thẳng `nslookup example.org 8.8.8.8` thì sao?
**Đáp:** Bị **3 luật tường lửa Outbound** chặn: `GioXanh-DNS-UDP`, `GioXanh-DNS-TCP`, `GioXanh-DoT`, áp cho nhóm **Interactive Users** ở cổng UDP 53, TCP 53, TCP 853. Kết quả `DNS request timed out`.

### Câu 20. Chặn cổng 53 như vậy thì chính agent làm sao hỏi DNS ra ngoài?
**Đáp:** Dịch vụ `GioXanhAgent` chạy dưới tài khoản **SYSTEM**, không thuộc Interactive Users, nên luật không chặn nó.

### Câu 21. Trẻ bật DNS-over-HTTPS (DoH) trong trình duyệt thì sao?
**Đáp:** Hai lớp:
- Proxy trả `NXDOMAIN` cho **20 tên máy chủ DoH phổ biến** (`dns.google`, `cloudflare-dns.com`, `mozilla.cloudflare-dns.com`…) và tên canary `use-application-dns.net` (báo Firefox tắt DoH).
- Ghi chính sách hệ thống tắt DoH: `DnsOverHttpsMode = off` cho Chrome, Edge, Brave, và chính sách tương ứng cho Firefox → công tắc DoH bị khóa.

### Câu 22. Trẻ mang máy sang Wi-Fi quán cà phê, DHCP cấp DNS mới thì bộ lọc có mất tác dụng không?
**Đáp:** Trước đây có, đã sửa bằng **`DnsKeeper` (`system_dns.py`)**: cứ 15 giây kiểm DNS các card mạng; card nào không còn trỏ `127.0.0.1` thì trỏ lại, và lấy DNS mạng mới cấp làm thượng nguồn cho proxy.

---

## Phần 5 — Lớp 3: HTTP/HTTPS proxy

### Câu 23. Đã có DNS proxy, sao còn làm HTTP proxy?
**Đáp:** DNS chỉ biết **tên miền**, không biết **đường dẫn**. Muốn chặn kiểu `youtube.com/shorts` thì cần proxy tầng ứng dụng.

### Câu 24. HTTP proxy bật thế nào?
**Đáp:** **Tùy chọn**, bật bằng cờ `--http-proxy`, nghe ở `127.0.0.1:8899`. Người dùng **tự đặt proxy trong Windows**; agent không tự đặt.

### Câu 25. Proxy xử lý `http://` và `https://` khác nhau thế nào?
**Đáp:**
- **`http://`:** trình duyệt gửi cả URL, ví dụ `GET http://youtube.com/shorts HTTP/1.1` → proxy thấy cả tên lẫn đường dẫn, gọi `path_blocked()`; trùng thì trả trang **`403 Forbidden`** báo Giờ Xanh đã chặn.
- **`https://`:** trình duyệt chỉ gửi `CONNECT youtube.com:443 HTTP/1.1` → proxy chỉ thấy **tên và cổng**; bị chặn thì trả `403`, được phép thì nối ống (`_pipe`) hai đầu, **không giải mã**. Nên với HTTPS chỉ chặn được theo tên.

### Câu 26. `path_blocked()` so đường dẫn ra sao để không chặn nhầm?
**Đáp:** Khớp theo **ranh giới `/`**: chặn `/shorts` và `/shorts/123`, nhưng không chặn nhầm `/shortsfan`.

### Câu 27. Sao không làm proxy MITM (cài chứng chỉ gốc để giải mã HTTPS) cho chặn được `youtube.com/shorts`?
**Đáp:** Hai lý do:
1. **Vi phạm Quy định 4:** giải mã HTTPS đọc được mật khẩu, tin nhắn, lịch sử duyệt web chi tiết của trẻ, vượt xa dữ liệu tối thiểu đã công bố và đồng thuận.
2. **Rủi ro bảo mật:** cài Root CA tự ký là lỗ hổng lớn nếu khóa bí mật bị lộ hoặc bị phần mềm khác lợi dụng.

---

## Phần 6 — Lớp 4: SafeSearch

### Câu 28. Ép SafeSearch làm thế nào?
**Đáp:** `safesearch.py`: khi hỏi `www.google.com`, `www.bing.com`, `www.youtube.com`, `duckduckgo.com`, DNS proxy trả bản ghi **`CNAME`** trỏ tới tên an toàn của hãng: `forcesafesearch.google.com`, `strict.bing.com`, `restrict.youtube.com`, `safe.duckduckgo.com`.

---

## Phần 7 — Luồng phụ huynh bấm chặn → máy trẻ

### Câu 29. Phụ huynh bấm chặn `facebook.com`, máy phụ huynh có gửi thẳng sang máy trẻ không?
**Đáp:** **Không.** Máy trẻ nằm sau **NAT của router nhà** (IP nội bộ dạng `192.168.1.x`, không có IP công cộng riêng), router chặn mọi kết nối lạ từ ngoài vào. Nên máy phụ huynh hay server đều không tự gọi vào máy trẻ được. Mọi thứ đi qua **OGK-Server** (trên VPS hoặc trong LAN).

### Câu 30. Bước đầu tiên, trình duyệt phụ huynh gửi gì?
**Đáp:** Request **`PUT /policy/{childId}`**, thân JSON có `blockedDomains: ["facebook.com"]`, kèm cookie phiên `ogk_session` và header `X-CSRF-Token`, qua **HTTPS (TLS 1.2+)**. Gói đi từ máy phụ huynh → router phụ huynh (NAT) → Internet hoặc LAN → cổng `8443`/`443` (dev: `8000`) của server.

### Câu 31. Server nhận rồi làm gì?
**Đáp:**
1. Xác thực phiên phụ huynh, kiểm tra phụ huynh có sở hữu trẻ này không.
2. Lưu chính sách vào SQLite (WAL), **tăng `Policy.version`** (ví dụ v30 → v31), ghi bảng `audit`.
3. Gọi **`ws.notify`** gửi **"chuông"** qua WebSocket `/ws/agent` tới máy trẻ.

### Câu 32. "Chuông" đó chứa nội dung chính sách luôn à?
**Đáp:** Không. Chuông **chỉ báo "có việc mới"**; agent phải tự gọi API tải chính sách về.

### Câu 33. Vậy chuông đi qua router NAT nhà trẻ bằng cách nào?
**Đáp:** Ngay từ lúc khởi động, agent **chủ động mở kết nối ra** server: một kênh **WebSocket `wss://`** giữ mở liên tục (ping/pong khoảng 20 giây để router không xóa phiên khỏi bảng NAT). Vì kết nối do máy trẻ mở ra, router đã lưu ánh xạ IP:cổng trong bảng NAT; khi server gửi chuông, router thấy khớp phiên TCP đang mở nên cho gói vào đúng máy trẻ.

### Câu 34. Nếu WebSocket rớt, chuông bị mất thì sao?
**Đáp:** Có dự phòng: tối đa **60 giây** sau, heartbeat `POST /events/heartbeat` gửi kèm `policyVersion` hiện có; server thấy cũ thì trả `policyStale: true` → agent biết phải tải lại.

### Câu 35. Agent tải và lưu chính sách mới thế nào?
**Đáp:** Gọi **`GET /policy/agent`** kèm `If-None-Match: "<version cũ>"`. Server trả JSON chính sách mới kèm `ETag: "31"`. Agent lưu vào **SQLite cục bộ** `C:\ProgramData\OGK-Agent\agent.db`; thư mục có ACL chỉ `SYSTEM` và `Administrators` được ghi.

### Câu 36. Giờ trẻ mở `facebook.com` thì chuyện gì xảy ra?
**Đáp:** Windows hỏi DNS tới `127.0.0.1:53` → `DnsProxy` tra chính sách mới → thấy bị chặn → trả **`NXDOMAIN`** → trình duyệt báo `ERR_NAME_NOT_RESOLVED`. Agent ghi sự kiện `blocked_domain` vào hàng đợi cục bộ rồi gửi lên server qua `POST /events`.

### Câu 37. Từ lúc phụ huynh bấm đến lúc máy trẻ áp dụng mất bao lâu?
**Đáp:** Đo qua LAN trên hai máy thật (T5, n = 30): **p50 0,49 s, p95 0,69 s, max 0,88 s**, yêu cầu dưới 5 giây. Đo chặn thật (T10): tên miền ra `NXDOMAIN` sau khoảng **1,5 s**; 69/69 tên đúng kỳ vọng.

---

## Phần 8 — Kiểm chứng bằng Wireshark

### Câu 38. Muốn bắt gói chứng minh DNS proxy chặn thật thì chuẩn bị gì?
**Đáp:**
- Cài **Wireshark kèm Npcap** (cần Npcap mới bắt được card Loopback trên Windows).
- Mở Wireshark bằng **Run as Administrator**.
- Trước mỗi lần thử chạy **`ipconfig /flushdns`**, nếu không Windows lấy từ cache và không sinh gói DNS mới.

### Câu 39. Bắt card mạng nào?
**Đáp:** Giữ `Ctrl` chọn **cùng lúc hai card**:
1. **Adapter for loopback traffic capture:** thấy luồng nội bộ `127.0.0.1 → 127.0.0.1` (trình duyệt ↔ DNS proxy cổng 53 hoặc HTTP proxy 8899).
2. **Wi-Fi (hoặc Ethernet):** thấy luồng đi ra ngoài (proxy → `8.8.8.8:53`, agent → server).

### Câu 40. Lọc hiển thị thế nào?
**Đáp:**
- DNS: `dns` hoặc `dns.qry.name contains "example"`.
- Agent ↔ server: `tcp.port == 8000` (hoặc `8443`), `http`, `websocket`.
- HTTP proxy: `tcp.port == 8899`.

### Câu 41. Với tên bị chặn (`nslookup example.org`) thì thấy gì?
**Đáp:**
- **Loopback:** các cặp hỏi–đáp `127.0.0.1 ↔ 127.0.0.1` (cả `A` và `AAAA`, cùng Transaction ID). Gói trả lời có `Flags: 0x8183`, **`Reply code: No such name (3)`**, `Answer RRs: 0`, một bản ghi Authority **SOA `blocked.gioxanh.invalid`** (TTL âm 30 s). Trả lời trong **3,4 ms**.
- **Wi-Fi:** **không có gói nào** cho tên này đi ra → chặn ngay tại máy trẻ.

### Câu 42. Với tên được phép (`nslookup example.com`) thì sao?
**Đáp:** Bốn bước:
1. Loopback: máy hỏi `127.0.0.1:53`.
2. Wi-Fi: proxy hỏi từ IP máy trẻ (ví dụ `192.168.10.35`) ra **`8.8.8.8:53`**.
3. Wi-Fi: `8.8.8.8` trả `Flags: 0x8180 (No error)` kèm IP thật.
4. Loopback: proxy chuyển câu trả lời lại cho `127.0.0.1`.

Phần proxy tự xử lý khi cho phép chỉ khoảng 1 ms.

### Câu 43. Đã thêm vào danh sách chặn mà tab đang mở vẫn vào được, vì sao?
**Đáp:** Chắc chắn là DNS chỉ chặn **kết nối mới**. Ba nguyên nhân **nhiều khả năng** (suy từ dấu vết hồ sơ trình duyệt, **chưa kiểm chứng từ bên trong trình duyệt**):
1. **Cache DNS** của Windows hoặc của trình duyệt còn giữ IP cũ.
2. **Service Worker** (ví dụ `www.youtube.com` lưu khung trang offline).
3. **Kết nối TCP / HTTP/2 đang mở sẵn** được dùng lại, không cần phân giải lại.

Cách thử đúng: cửa sổ ẩn danh mới, hoặc `chrome://net-internals` → Clear host cache + Flush socket pools.

---

## Phần 9 — Trẻ tìm cách gian lận

### Câu 44. Đã thử vượt rào bằng VPN chưa?
**Đáp:** Đã thử thật với **Cloudflare WARP** (M3): **vượt được phần chặn tên miền**, `facebook.com` đang bị chặn vẫn mở được.

### Câu 45. Vì sao WARP vượt được?
**Đáp:** Dịch vụ `CloudflareWARP` (`warp-svc.exe`) chạy **LocalSystem**, tự đổi DNS card mạng sang `127.0.2.2` và đẩy mọi lưu lượng (kể cả DNS) vào đường hầm mã hóa. Luật tường lửa cổng 53/853 chỉ áp cho Interactive Users nên không chặn được dịch vụ LocalSystem.

### Câu 46. Bật WARP rồi thì Giờ Xanh còn tác dụng gì không?
**Đáp:** Còn: đếm giờ, quota, khóa màn hình, chặn ứng dụng không phụ thuộc DNS nên vẫn chạy; khoảng 20 giây sau web phụ huynh hiện *"Phát hiện ứng dụng mới: cloudflare warp"*.

### Câu 47. Phần nào về WARP nhóm chưa rõ hoặc chưa thử?
**Đáp:** Nói thẳng ba điểm:
1. `DnsKeeper` lẽ ra trỏ DNS về `127.0.0.1` sau tối đa 15 giây nhưng lúc kiểm vẫn là DNS của WARP; chưa biết là agent trỏ lại rồi bị WARP ghi đè hay không chạy bước này (chưa đọc được `service.log`).
2. Chưa thử bằng tài khoản tiêu chuẩn `phuc`. Cài WARP cần quyền quản trị; còn bấm Connect khi đã cài sẵn có cần quyền quản trị không là **suy ra, chưa thử**.
3. Chưa thử chặn ứng dụng `cloudflare warp` từ web phụ huynh.

### Câu 48. Sao không chặn hẳn VPN?
**Đáp:** Đó là giới hạn của lọc DNS. Chặn mọi VPN hay giải mã TLS là kiểm soát toàn bộ mạng của máy, vượt mục đích đã công bố (Quy định 4). Lớp đối phó: trẻ dùng tài khoản tiêu chuẩn không cài được VPN mới; phụ huynh thấy ứng dụng mới sau ~20 giây; giới hạn thời gian vẫn áp dụng.

### Câu 49. Vào Safe Mode with Networking thì agent có chạy không?
**Đáp:** Đã thử thật (M3): dịch vụ `GioXanhAgent` ở trạng thái **`STOPPED` (mã thoát 1084)** vì không đăng ký khóa `SafeBoot`. (Trên máy thử, driver Wi-Fi cũng không nạp trong Safe Mode nên máy không có mạng.)

### Câu 50. Vậy sao không cho agent chạy cả trong Safe Mode?
**Đáp:** Safe Mode là đường hợp pháp để quản trị viên sửa máy hoặc gỡ phần mềm. Ép chạy trong Safe Mode là **chống gỡ cài đặt**, vi phạm Quy định 4. Biện pháp đúng: giữ trẻ ở quyền Standard User; vào Safe Mode cần mật khẩu tài khoản quản trị.

### Câu 51. Trẻ chỉnh đồng hồ Windows lùi hoặc tiến để gian lận giờ thì sao?
**Đáp:** Agent không tin hẳn đồng hồ máy:
- Đếm giờ dùng **`time.monotonic()`** (`clock.py`) nên chỉnh giờ hệ thống không làm giảm số phút đã dùng.
- Sau mỗi heartbeat, so giờ máy với **`serverTime`** của server, cộng nửa thời gian đi về (cách của Cristian, hàm `align_with_server`). Lệch quá 60 giây thì ghi sự kiện, phụ huynh thấy *"Giờ máy bị đổi"*. Bắt được cả khi đổi giờ **lúc agent đang tắt**.
- Hạn chính sách (`policy_grace_days = 7`) tính theo giờ thật nên chỉnh đồng hồ không làm hết hạn sớm.

### Câu 52. Đã đo phần chỉnh đồng hồ chưa?
**Đáp:** Đo trên hai máy thật (T9, 30/11): lùi 40 phút khi agent chạy → dashboard ghi sau 42 giây; tiến 2 giờ khi agent tắt → phát hiện ở heartbeat đầu (61 giây); qua nửa đêm quota không bị làm mới. **Nói thẳng:** mới lùi 40 phút chứ chưa phải 3 giờ như đề, vì chứng chỉ CA mới tạo nên lùi quá 45 phút thì TLS lỗi.

### Câu 53. Tắt ngang tiến trình agent (`taskkill /F`) thì sao?
**Đáp:**
- **Service Recovery** của Windows tự chạy lại sau **5 giây** ở lần hỏng 1 và 2, **60 giây** ở lần 3 (lần 3 mất mạng tạm ~63 giây vì DNS card vẫn trỏ `127.0.0.1` trong khi proxy đang tắt).
- Đo lại trên hai máy thật (T8): chạy lại sau 5,24 s và 5,08 s; DNS trả lời lại sau 6,56 s và 6,53 s; dashboard không báo ngoại tuyến.
- Trẻ dùng Standard User không có quyền `taskkill` tiến trình SYSTEM; trên một máy đã thử `sc.exe stop` bằng tài khoản `phuc`: bị từ chối. **Chưa thử** tắt dịch vụ trong Task Manager bằng tài khoản trẻ.

---

## Phần 10 — Đếm giờ, hết quota, khóa máy

### Câu 54. Đếm giờ chính xác đến đâu?
**Đáp:** Đề cho sai số ±30 giây mỗi giờ. Đo bằng `agent/tools/do_sai_so_gio.py` trong một giờ chơi Roblox liên tục: **+0,2 giây/giờ**. Lúc khóa màn hình không tính giờ. **Nói thẳng:** mới đo **một lần**, nên đo thêm một lần có bấm đồng hồ điện thoại song song.

### Câu 55. Hết quota thì khóa máy thế nào?
**Đáp:** Cho **60 giây ân hạn** rồi gọi `LockWorkStation`. Chỉ chặn thật khi chạy `--enforce`.

### Câu 56. Chặn ứng dụng thì làm sao?
**Đáp:** Gửi `WM_CLOSE`; quá 5 giây chưa đóng thì `TerminateProcess`. Nhận diện ứng dụng bằng **SHA-256 của tệp**. Không bao giờ đóng Explorer, Task Manager, màn hình khóa, terminal hay chính Giờ Xanh. Đo thật (T10): Notepad bị đóng sau 4,07 s.

### Câu 57. Hai máy của cùng một trẻ có dùng chung quota không?
**Đáp:** Có (T11): máy A báo 180 s, máy B thấy đúng 180 s, không đếm trùng; trễ cập nhật tối đa một nhịp heartbeat (60 s).

---

## Phần 11 — Bảo mật server và kết nối

### Câu 58. Phụ huynh đăng nhập web thì giữ phiên bằng gì? Sao không lưu token trong `localStorage`?
**Đáp:** Cookie `ogk_session` có cờ **`HttpOnly`**: JavaScript (nếu dính XSS) không đọc trộm được. Nhưng trình duyệt tự gửi cookie nên dễ bị **CSRF** → mọi request ghi (POST/PUT/DELETE) bắt buộc kèm header **`X-CSRF-Token`**.

### Câu 59. Còn agent trên máy trẻ xác thực bằng gì?
**Đáp:** Agent không chạy trong trình duyệt nên dùng **Access Token JWT sống 15 phút** + **Refresh Token**. Server chỉ lưu **bản băm SHA-256** của refresh token; máy trẻ lưu trong `agent.db` có ACL + DPAPI. Lộ access token thì chỉ dùng được tối đa 15 phút; thu hồi máy thì server từ chối `refresh` ngay.

### Câu 60. Ghép nối máy trẻ với phụ huynh thế nào?
**Đáp:** Mã **8 ký tự**, hết hạn sau **10 phút**. Phụ huynh đồng ý trước, trẻ đọc nội dung rồi **tự gõ "đồng ý"** mới được cấp token thiết bị.

### Câu 61. Trong mạng LAN, làm sao agent biết đang nói chuyện với đúng server, không bị giả mạo?
**Đáp:** Agent **không cho ghép nối qua `http://`** tới máy khác (trừ `127.0.0.1` lúc dev). Qua `https://` thì **ghim chứng chỉ**: `--ca ca.pem` (CA gia đình) hoặc `--fingerprint` (SHA-256). Mọi kết nối HTTPS và WSS sau đó chỉ tin đúng CA/chứng chỉ đã ghim, tối thiểu TLS 1.2. Có kẻ đứng giữa (MITM) thì bắt tay TLS hỏng ngay, trước khi kịp gửi token.

### Câu 62. Mất mạng một lúc rồi có lại, làm sao không bị cộng giờ hai lần?
**Đáp:** Mất mạng agent vẫn đếm, lưu vào hàng đợi **`outbox`** trong SQLite; mỗi sự kiện có mã duy nhất **`client_event_id`**. Gửi bù mà mạng đứt giữa chừng, agent gửi lại lô cũ thì server có ràng buộc **`UNIQUE (device_id, client_event_id)`** nên bỏ qua bản trùng.
Đã đo (T6): tắt Wi-Fi 602,7 s, server nhận đúng 600 s, không trùng; heartbeat đầu sau khi có mạng lại: 24,7 s.

### Câu 63. "Xóa trước, gửi sau" là gì?
**Đáp:** Khi phụ huynh bấm "Xóa toàn bộ dữ liệu" (`delete-data`), agent phải **xóa hàng đợi `outbox` trước** bước đẩy sự kiện lên server. Nếu ngược lại, dữ liệu cũ kẹt trong hàng đợi sẽ được gửi bù và "sống lại" trên server.

### Câu 64. Server ngừng một lúc thì agent xử lý ra sao?
**Đáp:** Đo T7 (server ngừng 90 s): agent lùi dần khi thử lại; khi server lên lại, heartbeat đầu sau 3,5 s, chuông WebSocket nối lại sau 32,6 s. Máy mất heartbeat quá 180 s thì bị báo ngoại tuyến (T3 đo: 182 s kể từ nhịp tim cuối).

---

## Phần 12 — Minh bạch, đồng thuận, dữ liệu

### Câu 65. App này khác phần mềm gián điệp ở chỗ nào?
**Đáp:** Năm ràng buộc cài thẳng vào code (Quy định 4):
1. **Đồng thuận hai bên khi ghép nối (`/enroll`):** phụ huynh đồng ý, trẻ tự gõ "đồng ý" mới có token.
2. **Luôn hiển thị:** Tray UI luôn ở khay hệ thống; Tray tắt quá 60 giây thì agent tự tạm dừng đếm và gỡ chặn (F5.9).
3. **Màn minh bạch (`/transparency`):** trẻ xem **đúng nguồn dữ liệu** (`build_dashboard`) mà phụ huynh xem, kể cả danh sách các lần phụ huynh mở báo cáo (`/audit/views`).
4. **Dữ liệu tối thiểu**, tự xóa sau 90 ngày.
5. **Trẻ thu hồi hoặc tự gỡ được.**

### Câu 66. Trẻ muốn thôi không dùng nữa thì làm gì?
**Đáp:** Hai đường:
- **Gửi yêu cầu thu hồi:** phụ huynh chỉ có nút `confirm-revoke`, **không có nút từ chối** (API `reject` trả `409`).
- **Tự gỡ:** `POST /devices/self/uninstall` trả `204`, máy ngừng được quản lý ngay, không cần phụ huynh đồng ý.

Sau đó server trả `403` cho mọi lần gọi tiếp của máy đó; agent ngừng ghi và xóa sạch dữ liệu cục bộ.

### Câu 67. Thu thập những gì, giữ bao lâu, liên quan luật nào?
**Đáp:** Chỉ **tên tiến trình** và **tên miền**. Không bàn phím, không ảnh màn hình, không camera/micro, không lưu URL đầy đủ của HTTPS. Tự xóa sau **90 ngày**, có nút "Xóa toàn bộ dữ liệu". Luật liên quan: **Nghị định 13/2023** về bảo vệ dữ liệu cá nhân (dữ liệu trẻ em là dữ liệu nhạy cảm).

### Câu 68. `PRIVACY.md` (F3.5) có gì? Trẻ đọc hiểu được không?
**Đáp:** `docs/PRIVACY.md` có **bảng dữ liệu** (thu gì, mục đích, giữ bao lâu, ai xem) và **bản dành cho trẻ** ở mục 7 bằng lời dễ hiểu, khớp màn Chính sách bản 1.2 trong app (nội dung gốc `web/src/content/policy.ts`). Nhóm duyệt 27/11. Chỗ chưa khớp hoàn toàn ghi thẳng ở mục 6. **Còn thiếu:** email liên hệ cuối mục 7.

### Câu 69. Mô hình mối đe dọa (F5.8) gồm gì?
**Đáp:** `docs/THREATMODEL.md` dùng **STRIDE** (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege), **19 mối** (đề yêu cầu ≥ 8), kèm checklist ASVS. Hai kịch bản đề bắt buộc:
- **Chính trẻ là kẻ tấn công:** đổi DNS, tắt dịch vụ, chỉnh đồng hồ, dùng VPN, Safe Mode.
- **Bị lạm dụng để theo dõi người lớn (stalkerware):** chặn bằng thiết kế — biểu tượng luôn hiện, hai bên cùng đồng ý, trẻ xem đúng dữ liệu phụ huynh xem, trẻ tự gỡ được.

Chỗ chưa đạt (ví dụ mật khẩu 12 ký tự) ghi thẳng trong file.

---

## Phần 13 — Câu chốt

### Câu 70. Điểm yếu lớn nhất của hệ thống?
**Đáp:** VPN/WARP vượt được lọc DNS; Safe Mode làm agent không chạy; tài khoản quản trị tắt được mọi thứ; kết nối đã mở sẵn vẫn vào được. Mọi biện pháp cục bộ giả định trẻ là **người dùng thường**. Lọc DNS là **nâng chi phí vượt rào**, không phải ranh giới an ninh tuyệt đối. Nói kèm điểm tốt: minh bạch và đồng thuận làm kỹ, test dày, tài liệu ghi rõ chỗ chưa kiểm.

### Câu 71. Vì sao không chặn trẻ gỡ app? Thế còn quản lý được gì?
**Đáp:** Phần mềm mà người bị quản lý không gỡ được thực chất là theo dõi cưỡng ép; Quy định 4 cấm chống gỡ. Trẻ tự gỡ được, nhưng việc đó được ghi lại và phụ huynh thấy ngay. Giá trị quản lý đến từ **sự đồng thuận** và minh bạch.

### Câu 72. Nhóm đã thử trên máy thật hay chỉ chạy test?
**Đáp:** Đã thử trên Windows 11 thật (23–27/11, một máy) và hai máy qua LAN (30/11). Phải nói rõ phần **chưa** thử:
- Khóa máy thật khi hết quota (chưa đo vì còn +75 phút bonus từ T4); chưa thử giờ ngủ và luồng xin thêm giờ trên máy thật.
- Tài khoản trẻ (tiêu chuẩn) tắt dịch vụ trong Task Manager; WARP và Safe Mode mới thử bằng tài khoản quản trị.
- Lùi đồng hồ 3 giờ như đề (mới lùi 40 phút).
- Mất mạng 1–2 giờ; đo sai số giờ lần hai bằng đồng hồ điện thoại.
- Dashboard trên điện thoại qua LAN (T13) và minh bạch/thu hồi/tự gỡ qua mạng (T12) chưa làm trong đợt hai máy; hết hạn chính sách sau 7 ngày chỉ dựa vào test tự động.
- Lệnh khẩn qua LAN (T4) đều "đã áp dụng" nhưng chưa xác nhận bằng mắt là màn hình máy trẻ có khóa.

### Câu 73. Em có hiểu mã không, AI viết bao nhiêu?
**Đáp:** Nói thật mức dùng AI (xem `git log` và `docs/AI_USAGE.md`) và cách kiểm soát: việc nào cũng có test, đối chiếu mã khi viết tài liệu, giao diện thử trên trình duyệt trước khi báo xong. Mỗi người chuẩn bị giải thích trôi chảy ba đoạn:
1. `policy.evaluate`: thứ tự khóa ngay → tạm nghỉ → hết quota → khung khóa → quy tắc ứng dụng → nhắc.
2. `dns_proxy.py` + `domain_filter.DomainFilter`: đọc gói, tra chính sách, trả NXDOMAIN hay chuyển tiếp.
3. `deps.owned_child` và `sessions.account_for`: chống IDOR và kiểm CSRF.

Gặp hàm lạ: "em chưa đọc kỹ hàm này, em xin mở ra đọc", đừng đoán.

### Câu 74. Có bao nhiêu test?
**Đáp:** **894** (web 229, máy chủ 227, agent 438, trong đó 25 kịch bản e2e).

---

## Phụ lục — Bảng số liệu cần thuộc

| Chỉ tiêu | Số đo | Yêu cầu / ghi chú |
|---|---|---|
| Sai số đếm giờ (F1.3) | +0,2 giây/giờ | ±30 giây/giờ; mới đo một lần |
| Trễ áp dụng chính sách qua LAN (T5) | p50 0,49 s · p95 0,69 s · max 0,88 s (n = 30) | dưới 5 giây |
| Lệnh khẩn qua LAN (T4) | 0,46–0,79 s (15 lệnh) | dưới 5 giây; chưa nhìn tận mắt máy trẻ khóa |
| Báo ngoại tuyến (T3) | 182 s kể từ nhịp tim cuối | ngưỡng 180 s |
| Mất mạng thật (T6) | 602,7 s; server nhận đúng 600 s; nhịp tim đầu sau 24,7 s | không đếm trùng |
| Server ngừng 90 s (T7) | nhịp tim đầu sau 3,5 s; chuông nối lại sau 32,6 s | agent lùi dần khi thử lại |
| Agent bị kết thúc (T8) | chạy lại ~5,1–5,2 s; DNS trả lời lại ~6,5 s | lần hỏng thứ 3: 60 s, mất DNS 63 s |
| Chỉnh đồng hồ (T9) | lùi 40 phút → ghi sau 42 s; tiến 2 giờ lúc tắt → 61 s | chưa lùi 3 giờ |
| Chặn thật (T10) | NXDOMAIN sau ~1,5 s; Notepad đóng sau 4,07 s | 69/69 tên đúng |
| Chung quota hai máy (T11) | máy B thấy đúng 180 s | trễ tối đa 60 s |
| DNS proxy trả lời khi chặn | 3,4 ms | khi cho phép, phần proxy ~1 ms |
| Số luật tường lửa / tên DoH chặn | 3 luật · 20 tên DoH | UDP 53, TCP 53, TCP 853 |
| Chu kỳ | heartbeat 60 s · DnsKeeper 15 s · watchdog 10 s · ping WS ~20 s | TTL âm 30 s, ân hạn khóa 60 s |
