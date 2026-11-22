
# Workflow tổng hợp của Giờ Xanh

> Lập ngày 2026-11-10, dựa trên nhánh `feature/agent-tray-ui` (commit `ef746b8`), sau khi đọc mã của `agent/`, `server/` và `web/`.
> Chỉ đọc mã, chưa chạy đo hiệu năng: các điểm ở mục 7 là nhận định, chưa phải số liệu đo.
> Chỉ vào file và **tên hàm** (không ghi số dòng) để tài liệu không lỗi thời mỗi lần sửa mã.
> 2026-11-17: mỗi luồng 3.1 đến 3.9 có thêm dòng **Mạng:** giải thích phần kiến thức mạng máy tính nằm bên dưới luồng đó. Hai mục mới 3.10 (DNS proxy) và 3.11 (đổi DNS sang 8.8.8.8, các cách vượt) là **thiết kế**: agent **chưa có** DNS proxy. Câu hỏi và đáp án vấn đáp rút từ đây nằm ở `docs/ra-soat/05-van-dap.md`.

## 1. Bức tranh chung

```
 Phụ huynh (web)                      MÁY CHỦ                          MÁY CỦA TRẺ (Windows)
 ┌───────────────┐   HTTPS + token   ┌──────────────┐   HTTPS + token   ┌────────────┐  127.0.0.1  ┌──────────┐
 │ dashboard     │ ────────────────► │ OGK-Server   │ ◄──────────────── │ OGK-Agent  │ ◄────────── │ Tray UI  │
 │ (poll 2,5 s)  │                   │ FastAPI      │   heartbeat 60 s  │ giữ token  │  mã bí mật  │ chỉ vẽ   │
 └───────────────┘                   │ SQLite (WAL) │ ═══ chuông WS ══► │ sổ tay     │             └──────────┘
                                     └──────────────┘   (chỉ báo "có    │ SQLite     │
                                                         việc")         └────────────┘
```

Ba nguyên tắc xuyên suốt:

- **Chuông chỉ báo "có việc"**, không mang dữ liệu. Mọi dữ liệu và xác nhận vẫn đi qua HTTPS có kiểm tra quyền. Mất chuông thì heartbeat vẫn đưa lệnh tới, chỉ chậm hơn.
- **Tray không giữ token máy chủ.** Chỉ agent giữ; Tray hỏi agent, agent hỏi máy chủ hộ.
- **Một nguồn dữ liệu cho cả hai bên** (Quy định 4): `/reports` (phụ huynh) và `/transparency` (trẻ) cùng gọi `build_dashboard`.

## 2. Hiện đang ở đâu

| Thành phần | Trạng thái |
|---|---|
| Web (`web/`) | Xong. Hai kho dữ liệu: giả (`src/data/`) và nối máy chủ (`src/data/remote/`) |
| Server (`server/`) | Xong, dùng được |
| Agent lát 1 (lõi), lát 2 (Tray UI) | Xong. Chạy bằng dòng lệnh, **chưa chặn thật**: `LogOnlyActions` chỉ ghi nhật ký |
| Agent lát 3 (chặn thật) | Chưa. Điểm nối: `agent/ogk_agent/cli.py` (`_run`, chỗ tạo `Agent(...)`) và `agent/ogk_agent/actions.py` |
| Agent lát 4 (Windows Service), lát 5 (DNS proxy) | Chưa |
| Mục tối ưu số 1 (đáp án chung cho luật) | Đang hỏi-đáp theo Quy định 3, chưa viết code |

## 3. Các luồng và file tương ứng

### 3.1 Ghép nối có đồng ý của trẻ

1. Phụ huynh đọc chính sách, tạo mã 8 ký tự (chữ in hoa và số, bỏ 0/O, 1/I/L, U) (hết hạn sau 10 phút): `server/ogk_server/routers/enroll.py` → `start`. Máy ở trạng thái `pending`.
   Trước khi nói gì với máy chủ, agent chọn chứng chỉ để **ghim** (E1, `agent/ogk_agent/tls.py`, `cli._certificate_to_pin`): CA của gia đình (`--ca`), hoặc chứng chỉ máy chủ đang trình mà dấu vân tay SHA-256 khớp `--fingerprint` hay được bố mẹ xác nhận bằng mắt. `http://` tới máy khác bị từ chối.
2. Trẻ nhập mã (agent gửi kèm **dấu vân tay**: SHA-256 có muối của `MachineGuid`, `agent/ogk_agent/fingerprint.py`): `enroll.py` → `claim`. Giới hạn 10 lần mỗi phút mỗi IP. Server trả nội dung đồng thuận (`content.py`) và một `claim_token`.
3. Trẻ **tự gõ "đồng ý"**: `agent/ogk_agent/enroll.py` → `is_agreement`, `pair`. Gõ gì khác hoặc để trống đều là không đồng ý.
4. Server nhận `consent`: `enroll.py` → `consent`. Đồng ý thì cấp **cặp token** (E2): token làm mới `ogk_...` trả **một lần** (chỉ lưu bản băm SHA-256) và token truy cập `ogka_...` hạn 15 phút; máy thành `online`. Không đồng ý vẫn được báo lên và ghi nhật ký.
   Từ đó mọi API và kênh chuông dùng token truy cập; còn dưới 60 giây hay bị 401 thì agent gọi `POST /enroll/refresh` bằng token làm mới để lấy cái mới (`api.ServerClient.access_token`). Máy đã thu hồi thì `refresh` trả 403.
5. Agent lưu token (mã hóa DPAPI) và chứng chỉ đã ghim vào sổ tay, `state = active`: `agent/ogk_agent/store.py` → `save_credentials`.
6. Lệnh: `agent/ogk_agent/cli.py` → `_pair`. Tab trẻ giả lập trên web: `web/src/child/RemotePairingFlow.tsx`.

**Mạng:** mọi bước là HTTP chạy trên TCP (cổng 8000 khi thử; 443 hoặc 8443 khi bật TLS). Agent là bên **chủ động gọi ra** (kết nối *outbound*): máy trẻ thường nằm sau NAT của router nhà nên máy chủ không gọi vào được, và nhờ vậy máy trẻ không phải mở cổng nào. Mã 8 ký tự (khoảng 6,6 × 10^11 khả năng) vẫn cần nhờ **giới hạn tần suất ở tầng ứng dụng** (10 lần mỗi phút mỗi IP, `ratelimit.py`), vì ai gọi được `/enroll/claim` cũng thử mã được. `claim_token` và token thiết bị là *bearer token* (ai cầm cũng dùng được) nên ngoài môi trường thử bắt buộc đi qua TLS: TLS chống nghe lén, chống sửa giữa đường và cho agent biết mình đang nói chuyện với đúng máy chủ. Agent không tin kho CA của Windows mà chỉ tin chứng chỉ đã ghim, và việc kiểm nằm trong bắt tay TLS (OpenSSL so chuỗi chứng chỉ với neo trước khi bắt tay xong), nên máy chủ giả mạo bị cắt trước khi agent gửi byte HTTP đầu tiên (dòng `Authorization: Bearer ...`). Cùng neo dùng cho kênh chuông `wss://`.

### 3.2 Đếm giờ (mỗi 3 giây)

1. Cảm biến đọc tên chương trình ở cửa sổ trước nhất và thời gian rảnh tay: `agent/ogk_agent/sensors/windows.py` → `sample`. Không đọc tiêu đề cửa sổ.
2. `agent/ogk_agent/agent.py` → `_sample_loop` → `record_sample`: nếu trẻ không rảnh tay thì cộng giây vào bảng `usage` (`usage.py` → `record`, `store.py` → `add_usage`). Mỗi lần cộng tối đa 3 chu kỳ, để máy ngủ đông không bị tính thành vài giờ.
3. `decide` → `policy.py` → `evaluate`: cho dùng, nhắc hoặc chặn. Thứ tự xét: hết quota → khung giờ khóa máy → quy tắc ứng dụng → nhắc.
4. `actions.py` → `LogOnlyActions.apply`: hiện chỉ ghi "đáng lẽ sẽ khóa máy".

**Mạng:** luồng này **không dùng mạng**: cảm biến và bộ đếm chạy hoàn toàn trên máy trẻ (Win32 `GetForegroundWindow`, `GetWindowThreadProcessId`, `GetLastInputInfo`), nên mất mạng không làm mất việc đếm giờ. Thời gian trôi qua đo bằng `time.monotonic()`: đồng hồ **đơn điệu** chỉ đi tới và không bị ảnh hưởng khi trẻ đổi giờ hệ thống. "Ngày hôm nay" thì vẫn lấy theo giờ tường nên là chỗ yếu (xem mục M6 của báo cáo kỹ thuật mạng).

### 3.3 Đồng bộ (mỗi 60 giây, hoặc ngay khi có chuông)

1. `agent.py` → `_sync_loop` → `sync_once`. Thất bại thì thử lại sau `min(60, 5 × 2^lần_lỗi)` giây.
2. **Heartbeat** `POST /events/heartbeat` (`server/ogk_server/routers/events.py` → `heartbeat`): server cập nhật `last_seen`, trả lệnh đang chờ (`sent`, `received`) và cờ `policyStale`.
3. **Làm lệnh** (`agent.py` → `_run_command`, `commands.py` → `apply_command`): báo `received` → áp dụng → báo `applied`. Lệnh đã áp dụng thì không làm lại (`store.py` → `was_applied`, `mark_applied`).
4. **Tải chính sách** nếu cũ: `GET /policy/agent` kèm ETag, chưa đổi thì 304 (`routers/policy.py` → `agent_policy`).
5. **Gửi sự kiện**: `usage.py` → `flush` đổi giây thành phút tròn, đưa vào hàng đợi `outbox`. `agent.py` → `_upload` gửi lô tối đa 500, tối đa 20 lô mỗi lần. Server bỏ sự kiện trùng nhờ `client_event_id` (`routers/events.py` → `ingest`) và chỉ xóa hàng đợi sau khi gửi xong.
6. Ứng dụng lạ lần đầu xuất hiện được thêm vào chính sách với nhóm "Chưa phân loại" để phụ huynh phân loại.
7. **Chính sách hết hạn** (mục 4.3, P5): mỗi lần đồng bộ được, agent ghi lại thời điểm (`store.save_last_contact`). Quá 7 ngày không liên lạc (`config.policy_grace_days`) thì `Agent._soften_if_expired` đổi "khóa" thành "nhắc" và báo cho trẻ; "Khóa ngay" của phụ huynh và chính sách bị sửa tay vẫn khóa.
8. **Chuông**: `agent/ogk_agent/chime.py` → `listen` giữ WebSocket tới `/ws/agent` (`server/ogk_server/routers/agent_ws.py`), tự nối lại với thời gian chờ tăng dần tới 60 giây.

**Mạng:** heartbeat là một **yêu cầu HTTP POST qua TCP** mỗi 60 giây. HTTP không giữ trạng thái nên mỗi lần đều mang `Authorization: Bearer`. Agent đóng kết nối rảnh sau 1 giây (`keepalive_expiry` trong `api.py`) vì máy chủ thường tự đóng kết nối rảnh sau 2 đến 5 giây; dùng lại đúng lúc đó thì gặp `ReadError` (cuộc đua giữa hai đầu cùng đóng kết nối TCP). Tải chính sách dùng **yêu cầu có điều kiện** (`ETag` và `If-None-Match`, trả `304 Not Modified` với thân rỗng) để tiết kiệm băng thông. Sự kiện gửi **theo lô** và **lũy đẳng** (`client_event_id`): TCP chỉ bảo đảm byte tới đủ *trong một kết nối*; khi kết nối đứt giữa chừng, agent không biết máy chủ đã xử lý lô hay chưa, nên phải gửi lại và máy chủ phải chống đếm trùng. Thử lại dùng **lùi theo cấp số nhân** (`min(60, 5 × 2^lần_lỗi)`) để không dội máy chủ đang gặp sự cố. WebSocket bắt đầu bằng một yêu cầu HTTP `Upgrade: websocket`, máy chủ đáp `101 Switching Protocols`, rồi **cùng kết nối TCP đó** chuyển sang khung WebSocket; `ping` và `pong` định kỳ giữ bảng theo dõi kết nối (NAT) của router khỏi xóa kết nối rảnh, vì router gia đình thường xóa sau vài phút im lặng.

### 3.4 Phụ huynh đổi chính sách, cho thêm giờ, duyệt yêu cầu

1. **Đổi chính sách**: `routers/policy.py` → `put_policy`. Có đổi thì tăng số bản, ghi nhật ký từng thay đổi, tạo lệnh `policy`.
2. **Cho thêm giờ trực tiếp**: `routers/policy.py` → `grant_bonus` tạo lệnh `grant-time`.
3. **Duyệt yêu cầu của trẻ**: `routers/requests.py` → `approve` tạo lệnh `grant-time`, `open-app` hoặc `open-site`.
4. Mọi lệnh đều qua `services/commands.py` → `create`: ghi lệnh `sent`, rồi `server/ogk_server/ws.py` → `notify` rung chuông.
5. Agent nhận chuông → chạy lại luồng 3.3. Khi báo `applied`, server chạy `services/commands.py` → `apply_effects` (cộng `bonus_minutes`, sửa danh sách tên miền, ghi nhật ký).
6. **Giờ thưởng agent tự cộng**: server không tăng số bản chính sách khi cho thêm giờ, nên agent tự cộng vào sổ tay (`commands.py` → `grant-time`), và khi tải chính sách chỉ **nâng** giờ thưởng, không bao giờ hạ.
7. Trạng thái lệnh: `sent → received → applied | failed`, hoặc `cancelled`. Chỉ hủy được lệnh còn ở `sent`; chỉ gửi lại được lệnh `failed`.

**Mạng:** có **hai kênh độc lập**: dữ liệu và xác nhận đi qua HTTPS (có kiểm tra quyền), còn "chuông" đi qua WebSocket và chỉ báo "có việc". Lý do: tin WebSocket có thể mất (đứt mạng đúng lúc) nhưng lệnh đã nằm trong cơ sở dữ liệu, nên heartbeat kế tiếp vẫn mang tới. Hệ quả là lệnh được giao theo kiểu **ít nhất một lần** (*at-least-once*): có thể tới lặp, nên agent phải chịu được lệnh đến hai lần (`store.was_applied`). Độ trễ đo thật (báo cáo kỹ thuật mạng, M4.3; 30 lần mỗi chế độ, trên loopback): có chuông p50 0,375 giây, p95 0,392 giây (n = 30); không có chuông p50 28,6 giây, p95 56,3 giây, từ 1,0 đến 58,8 giây (n = 30), tức trải trong một chu kỳ heartbeat. Đề yêu cầu 5 giây cho lệnh khẩn và 60 giây cho chính sách.

### 3.5 Trẻ xin thêm giờ

1. Cửa sổ `agent/ogk_agent/tray/ui.py` → `RequestWindow` → `tray/client.py` → HTTP `127.0.0.1` kèm mã bí mật.
2. Cổng nội bộ `agent/ogk_agent/local_api.py`: `_authorize` kiểm tra `Host` đúng, **không có `Origin`** (chặn trang web), và mã bí mật; `_route` → `_child_request` kiểm tra loại yêu cầu (chỉ `time` và `revoke`), số phút 1 đến 1440, lý do không rỗng.
3. `agent.py` → `create_request` → `ServerClient.create_request` → `routers/requests.py` → `create`. Đang có yêu cầu xin giờ chờ thì trả 409. Ghi nhật ký.
4. Phụ huynh thấy yêu cầu ở web nhờ polling (3.8), bấm duyệt → luồng 3.4.
5. Tray nhận kết quả: hỏi trạng thái mỗi 5 giây, danh sách yêu cầu mỗi 20 giây (`tray/app.py` → `_poll_loop`), rồi hiện thông báo nhỏ.

**Mạng:** có hai chặng: Tray gọi agent qua **TCP loopback** `127.0.0.1` (không ra khỏi máy, không đi qua card mạng) và agent gọi máy chủ qua HTTPS. Cổng nội bộ chỉ nghe `127.0.0.1` chứ không nghe `0.0.0.0` (nghĩa là không nghe trên card mạng nào), nhưng vẫn đòi **mã bí mật**, vì mọi chương trình và mọi trang web trên máy trẻ đều gọi được địa chỉ loopback. Cổng từ chối yêu cầu có header `Origin` (trình duyệt luôn gắn khi một trang web gọi sang, nên chặn được trang độc gọi `fetch("http://127.0.0.1:...")`) và kiểm tra header `Host` để chống **DNS rebinding**: kẻ xấu cho tên miền của hắn trỏ về `127.0.0.1` để trình duyệt coi cổng này là cùng nguồn gốc; lúc đó `Host` là tên của hắn chứ không phải `127.0.0.1`. Có thể thay bằng **named pipe** của Windows (không có bề mặt tấn công từ trình duyệt, và đặt được ACL cho người dùng được kết nối).

### 3.6 Thu hồi đồng thuận, gỡ app, xóa dữ liệu

Bốn đường đều dẫn tới `server/ogk_server/services/devices.py` → `stop_managing`: đổi trạng thái máy, hủy lệnh đang chờ, hủy yêu cầu đang chờ, rung chuông `revoked`.

| Đường | Ở đâu |
|---|---|
| Phụ huynh thu hồi trực tiếp | `routers/children.py` → `revoke_device` |
| Trẻ gửi yêu cầu thu hồi, phụ huynh **chỉ xác nhận** (duyệt hay từ chối đều trả 409) | `routers/requests.py` → `confirm_revoke` |
| Trẻ tự gỡ | `routers/sync.py` → `uninstall_self`; phía agent `agent.py` → `uninstall` (mất mạng vẫn xóa sạch trên máy) |
| Phụ huynh gỡ hẳn thiết bị | `routers/children.py` → `unlink_device` (xóa luôn dòng thiết bị; theo `deps.py` → `current_device`, lần gọi sau của agent nhận 401 thay vì 403) |

Phía agent: gặp **403** → `agent.py` → `_on_revoked` → `store.py` → `stop_managing` (xóa `usage`, `outbox`, `bonus`, `allowance`, đặt `state = revoked`) và `actions.release()`. Vòng đồng bộ thấy `state != active` thì dừng; `cli.py` chờ thêm 12 giây để Tray kịp báo lý do. Gặp **401** → `_on_unauthorized` → `unpair` (xóa sạch, coi như chưa ghép nối).

**Xóa toàn bộ dữ liệu** (`routers/children.py` → `delete_child_data`): server xóa ngay `usage_events` và `requests`, đặt lại giờ thưởng, tạo lệnh `delete-data`; **giữ** chính sách và nhật ký. Agent xử lý lệnh này ngay sau heartbeat và **trước** bước gửi sự kiện, để dữ liệu cũ không "sống lại" trên server.

**Mạng:** máy trẻ biết mình bị thu hồi nhờ mã **HTTP 403**, khác với **401**: 401 nghĩa là "bạn là ai?" (token sai hoặc không có), 403 nghĩa là "tôi biết bạn nhưng không cho phép". Có hai đường báo, vì mạng không đáng tin: chuông `{"type": "revoked"}` để biết ngay, và 403 ở lần gọi kế tiếp nếu chuông mất. Riêng **gỡ** thì agent xóa sạch trên máy **trước** rồi mới báo máy chủ, nên không phụ thuộc mạng: gỡ được cả khi mất kết nối (`agent.uninstall`).

### 3.7 Báo cáo và Màn hình minh bạch

1. Phụ huynh: `routers/reports.py` → `report`. **Ghi nhật ký trước** rồi mới trả dữ liệu, để trẻ thấy.
2. Trẻ: `routers/reports.py` → `transparency` (token thiết bị), phía agent `agent.py` → `transparency`, cửa sổ `tray/ui.py` → `TransparencyWindow`.
3. Cả hai gọi `services/reports.py` → `build_dashboard`: một truy vấn gom 30 ngày, rồi tính 1, 7, 30 ngày trong bộ nhớ. Danh sách `parentViews` là những lần phụ huynh đã xem.

**Mạng:** phụ huynh và trẻ gọi **hai endpoint khác nhau** (`/reports/{id}` bằng JWT, `/transparency` bằng token thiết bị) nhưng cùng một hàm dựng. Phân quyền dựa vào **loại token** (JWT của phụ huynh hay token truy cập `ogka_...` của máy), **không** dựa vào địa chỉ IP: máy trẻ và máy phụ huynh có thể ở cùng một mạng LAN nên IP không phân biệt được ai là ai (và IP có thể bị giả mạo hay đổi). Máy chủ chỉ thấy địa chỉ IP nguồn của kết nối TCP, thông tin này dùng cho giới hạn tần suất và (nên bổ sung) nhật ký kiểm toán.

### 3.8 Web hỏi lại trạng thái

1. `web/src/data/remote/RemoteProvider.tsx` → `sync`: cứ 2,5 giây (`POLL_MS`) hỏi `/sync/parent` hoặc `/sync/device`, tạm dừng khi tab ẩn.
2. Server dựng cả trạng thái bằng `server/ogk_server/routers/sync.py` → `build_state` (cùng một hàm cho phụ huynh và máy trẻ).
3. Ghi dữ liệu: `web/src/data/remote/calls.ts` đổi hành động giao diện thành lệnh REST. Giao diện cập nhật ngay (lạc quan), rồi thay bằng bản máy chủ trả về.
4. Tab "máy trẻ" của web còn **giả lập agent** (heartbeat mỗi 10 giây, chuông WebSocket): chỉ để bấm thử, không chặn gì thật.

**Mạng:** trình duyệt gắn **chính sách cùng nguồn gốc** (*same-origin policy*): nguồn gốc là bộ ba giao thức, tên miền, cổng, nên web ở `http://localhost:5173` và API ở `http://127.0.0.1:8000` là **khác nguồn gốc**. Để web đọc được phản hồi, máy chủ phải bật **CORS**: với yêu cầu có `Authorization` hoặc thân JSON, trình duyệt gửi trước một yêu cầu **preflight** bằng phương thức `OPTIONS`, máy chủ đáp các header `Access-Control-Allow-*` (xem `main.py`, `CORSMiddleware`, chỉ cho phép nguồn gốc trong `OGK_CORS_ORIGINS`). Vì vậy phải mở web bằng `localhost`, không phải `127.0.0.1`. Mỗi lần hỏi 2,5 giây là một yêu cầu HTTP độc lập (không trạng thái); đổi sang WebSocket hay SSE sẽ ít yêu cầu hơn nhưng phải giữ kết nối và lo nối lại khi đứt.

### 3.9 Dọn dữ liệu

- Server: `server/ogk_server/retention.py` → `purge_loop` chạy lúc khởi động (`main.py`) rồi mỗi giờ; `purge_expired` xóa `usage_events` quá 90 ngày và ghi nhật ký.
- Agent: `store.py` → `prune`, gọi từ `usage.py` → `flush`, giữ 7 ngày.

**Mạng:** không dùng mạng, trừ lệnh "Xóa toàn bộ dữ liệu" của phụ huynh đi qua kênh lệnh như ở 3.4.

### 3.10 Luồng DNS proxy: trẻ mở một trang bị chặn (thiết kế, chưa làm)

> **Đang làm (21/11/2026).** Bước chuyển tiếp đã có trong mã: `agent/ogk_agent/dns_proxy.py` nghe `127.0.0.1:53` qua UDP và TCP, tự đọc gói DNS, chuyển lên thượng nguồn, trả SERVFAIL khi mọi thượng nguồn im, FORMERR khi gói hỏng; đã chạy thật `nslookup example.com 127.0.0.1` qua proxy lên 8.8.8.8. Mở cổng 53 không cần quyền quản trị; trên máy thử, dịch vụ ICS của Windows đã nghe `0.0.0.0:53` nhưng `127.0.0.1:53` vẫn mở được. **Đã thêm:** bước 3 và 4 (D2: khớp theo ranh giới nhãn, NXDOMAIN kèm SOA 30 giây); bước 1 (D3: `system_dns.py`, dịch vụ trỏ DNS của các card có default gateway về `127.0.0.1` và `::1`, sao lưu cấu hình gốc vào `dns_backup.json`, lấy chính DNS cũ làm thượng nguồn, trả lại đúng như cũ mỗi khi dịch vụ dừng, khi gỡ, khi bị thu hồi). SafeSearch (D4: `safesearch.py`, tên của Google, Bing, YouTube, DuckDuckGo được trả bằng CNAME sang tên an toàn của chính nhà cung cấp; câu hỏi HTTPS loại 65 trả "không có dữ liệu" để không lách qua gợi ý IP). Nhóm tên miền ở bước 3 (D5, đề F2.4: 6 nhóm theo bảng `docs/du-lieu-kiem-thu/phan-loai-ten-mien.csv`, máy chủ gửi bảng kèm chính sách có chữ ký; tên miền thuộc nhóm của mục khớp dài nhất; ở chế độ "chặn danh sách", nhóm bị chặn thì chặn trừ ngoại lệ "luôn cho phép"). **Thời gian vào từng trang (D6):** mỗi câu hỏi A, AAAA, HTTPS mở được (không bị chặn) đánh dấu trang của nó (tên miền cấp hai; tên CDN tính cho trang chủ, như `googlevideo.com` cho YouTube; quảng cáo, đo lường, hạ tầng Windows bỏ qua) là "đang mở" trong 3 phút, chỉ trong bộ nhớ. Lúc lấy mẫu, nếu trình duyệt ở cửa sổ trước nhất và trẻ đang dùng máy thật, số giây chia đều cho các trang đang mở. Phút tròn gửi lên thành `domain_query` (subject là tên miền cấp hai, `duration_sec`); máy chủ cộng thành top 10. Là **ước lượng**: trang đọc lâu mà không hỏi DNS quá 3 phút thì phần sau chỉ tính cho trình duyệt; tab nền vẫn hỏi DNS thì được chia phần.

Trình duyệt cần biết địa chỉ IP của `www.game-online.example` trước khi mở kết nối TCP tới cổng 443 của nó. Việc "tên sang IP" do **DNS** làm. Chặn bằng DNS là chặn **trước khi có địa chỉ IP**, nên không có kết nối nào tới trang đó.

```
 Trình duyệt ──► stub resolver của Windows ──► DNS proxy của agent ──► (không bị chặn) máy chủ DNS thượng nguồn
 (bộ đệm 1)      (dịch vụ DNS Client, bộ đệm 2)   127.0.0.1:53  (bộ đệm 3)    ví dụ DNS của nhà mạng
                          ◄──────── trả lời ◄────────  tra chính sách ◄────────  trả lời
```

1. **Bộ đệm và `hosts`.** Trình duyệt hỏi bộ đệm của chính nó, rồi nhờ hệ điều hành. Windows xem tệp `hosts`, rồi bộ đệm của dịch vụ DNS Client. Nếu chưa có thì **stub resolver** (bộ phân giải "mỏng" chỉ biết hỏi một máy chủ rồi chờ) gửi truy vấn tới **máy chủ DNS đã cấu hình cho card mạng**. Agent đặt giá trị này thành `127.0.0.1` (và `::1` cho IPv6).
2. **Truy vấn.** Là một gói **UDP** tới `127.0.0.1:53` (cổng nguồn tạm thời). Nội dung: ID 16 bit để ghép câu hỏi với câu trả lời, cờ RD=1 (xin giải quyết đệ quy), và một câu hỏi {QNAME `www.game-online.example`, QTYPE `A` (1), QCLASS `IN`}. Thường kèm truy vấn `AAAA` (28) song song cho IPv6, và loại `HTTPS` (65) với trình duyệt mới.
3. **Tra chính sách.** Proxy chuẩn hóa tên (chữ thường, bỏ dấu chấm cuối) rồi xét: tên có **bằng** một mục chặn hoặc có **đuôi** là một mục chặn (khớp theo ranh giới nhãn: `www.game-online.example` khớp `game-online.example`; `notgame-online.example` thì **không**). Xét thêm nhóm của tên miền (6 nhóm của đề) và chế độ (chặn danh sách hay chỉ cho phép).
4. **Bị chặn.** Proxy tự dựng phản hồi, **không hỏi ai**: cùng ID, cờ QR=1 (đây là câu trả lời), RCODE=3 **NXDOMAIN** ("tên này không tồn tại") hoặc trả địa chỉ "hố đen" `0.0.0.0` và `::`, với TTL ngắn (30 đến 60 giây). Ghi sự kiện `blocked_domain` (chủ thể là tên miền cấp hai, không phải URL) vào hàng đợi; Tray hiện thông báo lý do cho trẻ.
5. **Không bị chặn.** Proxy chuyển truy vấn lên máy chủ DNS thượng nguồn bằng UDP cổng 53 (nếu phản hồi quá lớn bị cắt, cờ TC=1 thì hỏi lại bằng TCP cổng 53), nhận câu trả lời, lưu bộ đệm theo TTL, rồi trả về cho stub resolver với đúng ID. Đánh dấu trang "đang mở" để tính thời gian (`domain_query`, xem ghi chú đầu mục).
6. **Kết quả.** Stub resolver nhận NXDOMAIN thì trình duyệt báo `ERR_NAME_NOT_RESOLVED`. Không có địa chỉ IP nên **không có kết nối TCP nào** tới trang đó, kể cả HTTPS (không cần giải mã gì).

**Kiểm chứng sau này:** `nslookup www.game-online.example 127.0.0.1` phải trả `Non-existent domain`; bắt gói bằng Wireshark (cần Npcap để bắt loopback) với bộ lọc `udp.port == 53` để thấy gói truy vấn và gói phản hồi RCODE=3 cùng ID.

**Vì sao chặn ở DNS** (bảng M2): tệp `hosts` là danh sách tĩnh, không có "toàn bộ tên miền con", sửa được dễ; DNS proxy cân bằng giữa độ chính xác, chi phí và ảnh hưởng hiệu năng; proxy HTTP(S) lọc được theo đường dẫn nhưng với HTTPS phải "giả chứng chỉ" (cài chứng chỉ gốc vào máy trẻ) nên xâm phạm riêng tư và làm hỏng ứng dụng ghim chứng chỉ; bộ lọc WFP (Windows Filtering Platform) chặn theo IP, cổng, tiến trình nhưng không biết tên miền.

**Giới hạn cố hữu của chặn bằng DNS:**

- **Không thấy đường dẫn** (`/abc`): DNS chỉ biết tên máy. Một tên máy phục vụ cả nội dung tốt lẫn xấu thì bị chặn cả hai.
- **Bộ đệm.** Stub resolver và trình duyệt giữ câu trả lời cũ đến hết TTL, và kết nối TCP đã mở sẵn **không bị cắt**. Khi phụ huynh đổi chính sách, agent phải xóa bộ đệm DNS (`ipconfig /flushdns` hoặc API tương đương) và trả TTL ngắn. **Bộ đệm âm** (RFC 2308) giữ cả câu trả lời NXDOMAIN, nên khi phụ huynh duyệt "Xin phép mở trang" cũng phải xóa bộ đệm, nếu không trang vẫn "không tồn tại" thêm một lúc.
- **Địa chỉ IP trực tiếp** (gõ `http://203.0.113.7`) không qua DNS.
- **SNI và ECH.** Tên máy còn xuất hiện **không mã hóa** trong gói `ClientHello` của TLS (trường SNI), nên có thể lọc ở tầng mạng mà không giải mã. Tiện ích *Encrypted Client Hello* (ECH) che trường này; không ảnh hưởng chặn bằng DNS vì DNS xảy ra trước.

### 3.11 Đổi DNS sang 8.8.8.8 và các cách vượt (đề: NÊN CÓ ở F2, và hạng mục M3)

**Chuyện gì xảy ra.** Proxy chỉ hiệu lực khi hệ điều hành *chịu hỏi* nó. Nếu card mạng bị đặt DNS là `8.8.8.8`, stub resolver gửi truy vấn **thẳng tới 8.8.8.8 cổng 53**, không đi qua `127.0.0.1`: bộ lọc bị vượt.

**Đề cho hai lựa chọn: "chứng minh vẫn bị chặn hoặc giải thích giới hạn".**

- **Giải thích giới hạn** (làm được ngay): đoạn trên, cộng bảng bên dưới.
- **Chứng minh vẫn bị chặn** (cần DNS proxy và quy tắc tường lửa, **mã đã có từ 22/11/2026**: `install-service --enforce` thêm luật chặn UDP/TCP 53 và TCP 853 đi ra cho người dùng đăng nhập, agent chạy dưới SYSTEM không bị chặn; `service.FIREWALL_RULES`): làm theo thứ tự ① bật proxy và quy tắc chặn cổng 53; ② bằng quyền quản trị, đặt DNS card mạng thành `8.8.8.8`; ③ chạy `nslookup tenmien-bi-chan.example 8.8.8.8` rồi mở trang bằng trình duyệt: truy vấn **hết thời gian chờ** vì gói bị loại, trang không mở được (kết quả là "mất DNS" chứ không phải "lách được"); ④ quan sát agent phát hiện DNS khác `127.0.0.1`, đặt lại và ghi sự kiện; ⑤ chụp Wireshark gói UDP 53 đi tới `8.8.8.8` không có phản hồi. Nếu **không** có quy tắc tường lửa thì ghi nhận đúng là vượt được và nêu đây là giới hạn.

**Biện pháp theo tầng, từ rẻ đến đắt:**

1. **Quyền.** Trên Windows, đổi DNS của card mạng cần **quyền quản trị** (hộp thoại UAC). Tài khoản trẻ ở nhóm Users thì không đổi được: đây là lớp phòng thủ đầu tiên và rẻ nhất.
2. **Chặn cổng 53 đi ra ngoài.** Quy tắc của Windows Firewall hoặc WFP: chặn UDP và TCP cổng 53 tới mọi địa chỉ **trừ** `127.0.0.1` và `::1` (cộng ngoại lệ cho chính tiến trình agent khi nó hỏi máy chủ thượng nguồn).
3. **Canh cấu hình.** Dịch vụ (chạy dưới SYSTEM) kiểm tra định kỳ rằng DNS của mọi card mạng là `127.0.0.1`; sai thì đặt lại và ghi sự kiện làm dấu vết cho phụ huynh.
4. **Nhiều card mạng.** Windows có thể hỏi DNS trên **nhiều card song song** (giải quyết tên cho máy nhiều giao diện), nên card phụ (Wi-Fi, USB tethering) làm rò rỉ truy vấn. Đặt `127.0.0.1` cho mọi card và để quy tắc ở mục 2 bịt chỗ rò.

**Những cách vượt không bịt hết được bằng cổng 53:**

| Cách | Vì sao qua được | Đối phó | Còn lại |
|---|---|---|---|
| **DNS-over-HTTPS** trong trình duyệt (Chrome, Edge, Firefox) | Truy vấn đi trong HTTPS cổng 443 tới máy chủ DoH, hòa lẫn với lưu lượng web, không dùng cổng 53 | Chặn tên miền DoH phổ biến (`docs/du-lieu-kiem-thu/doh-diem-cuoi.csv`); trả `NXDOMAIN` cho tên canary `use-application-dns.net` (Firefox hiểu "mạng có bộ lọc" và tự tắt DoH); đặt chính sách máy tắt DoH cho Chrome, Edge, Brave (khóa `DnsOverHttpsMode`) và Firefox (`DNSOverHTTPS`). **Đã có mã từ 22/11/2026** (`agent/ogk_agent/doh.py`, `service.DOH_POLICIES`) | Máy chủ DoH lạ hoặc địa chỉ IP trực tiếp |
| **DNS-over-TLS** | Cổng 853 | Chặn TCP 853 đi ra | Ít trình duyệt dùng |
| **VPN, proxy công cộng, Tor** | Toàn bộ lưu lượng, kể cả DNS, vào đường hầm mã hóa | Ghi nhận cài đặt VPN và card mạng ảo mới | Không chặn triệt để ở tầng mạng; dựa vào đồng thuận |
| **Truy cập bằng địa chỉ IP** | Không qua DNS | Chặn theo IP bằng WFP | Danh sách IP của một tên miền đổi liên tục (cuộc chạy đua) |
| **Safe Mode, khởi động từ USB** | Agent không chạy | Mật khẩu BIOS và Windows (ngoài phạm vi) | Chấp nhận rủi ro |
| **Tài khoản Windows khác, quyền quản trị** | Chính sách gắn với tài khoản; quản trị tắt được mọi thứ | Tài khoản trẻ ở nhóm Users; agent chạy SYSTEM | Trẻ là quản trị thì hết bảo vệ |
| **Kết thúc tiến trình agent** | Proxy tắt | Service Recovery Options của Windows tự khởi động lại | Trẻ gỡ được hợp pháp (Quy định 4). Lưu ý: DNS đang trỏ `127.0.0.1` mà không ai nghe thì máy **mất phân giải tên** (tự "đóng"), nên trẻ phải khởi động lại hoặc gỡ |

**Kết luận để nói khi vấn đáp:** lọc bằng DNS là **biện pháp nâng chi phí**, không phải ranh giới an ninh. Giờ Xanh dựa trên đồng thuận, nên mục tiêu là làm cho việc lách **mất công và để lại dấu vết**, không phải ngăn tuyệt đối.

## 4. Các máy trạng thái cần nhớ

| Đối tượng | Trạng thái |
|---|---|
| Máy (server) | `pending` → `online` ⇄ `offline` (hiện ngoại tuyến sau 180 giây không heartbeat) → `revoked` hoặc `uninstalled` |
| Agent (sổ tay) | `unpaired` → `active` → `revoked` (hoặc về `unpaired` khi gỡ/401) |
| Lệnh | `sent` → `received` → `applied` / `failed`; `cancelled` |
| Yêu cầu | `pending` → `approved` / `rejected` / `cancelled`; yêu cầu thu hồi: `pending` → `confirmed` |
| Ghép nối | `waiting` → `code-entered` → `child-agreed` / `child-declined` |

## 5. Con số cần nhớ

| Việc | Giá trị | Nơi đặt |
|---|---|---|
| Lấy mẫu | 3 giây (để khóa trong 5 giây, F1.2) | `agent/ogk_agent/config.py`, `cli.py` (`--sample`) |
| Heartbeat | 60 giây | `cli.py` (`--heartbeat`) |
| Chính sách hết hạn (chỉ nhắc, không khóa) | 7 ngày không liên lạc được máy chủ | `agent/ogk_agent/config.py` (`policy_grace_days`) |
| Một lần lấy mẫu tính tối đa | 3 chu kỳ | `agent.py` (`MAX_GAP_TICKS`) |
| Lô gửi sự kiện | 500 sự kiện, tối đa 20 lô | `agent.py` (`UPLOAD_BATCH`, `MAX_BATCHES_PER_SYNC`) |
| Tray hỏi agent | 5 giây (danh sách yêu cầu: 20 giây) | `tray/app.py` (`POLL_SECONDS`, `REQUESTS_EVERY`) |
| Web hỏi máy chủ | 2,5 giây | `RemoteProvider.tsx` (`POLL_MS`) |
| Hạn mã ghép nối | 10 phút | `OGK_PAIRING_MINUTES` |
| Ngoại tuyến sau | 180 giây | `OGK_OFFLINE_AFTER_SECONDS` |
| Giữ dữ liệu | 90 ngày | `OGK_RETENTION_DAYS` |
| Giới hạn tần suất | 300 yêu cầu/phút/IP | `OGK_RATE_LIMIT_PER_MINUTE` |

## 6. Chưa làm (đã ghi trong README)

- Chặn thật (lát 3), Windows Service (lát 4), DNS proxy (lát 5). Agent chưa gửi sự kiện tên miền.
- Tray chưa tự khởi động cùng Windows. Cảm biến phải nằm trong phiên của trẻ khi lên Service (session 0).
- OTP quên mật khẩu hiện thẳng trong phản hồi khi bật `OGK_DEV_MODE`; đăng nhập Google chưa kiểm tra `id_token`; chưa có migration.
- Giới hạn tần suất và quản lý WebSocket nằm trong RAM, nên chỉ đúng khi chạy một tiến trình.

## 7. Điểm có thể tối ưu (xếp theo độ đáng làm)

| # | Chỗ | Vấn đề | Hướng sửa |
|---|---|---|---|
| 1 | Luật cho dùng / nhắc / chặn: web `data/selectors.ts` + `data/schedule.ts`, agent `policy.py`, server `services/policy.py` (`quota_on`) | Viết lại bằng tay ở 3 nơi, test của mỗi bên tự viết. Đã lệch chữ ở thông báo hết giới hạn ứng dụng: web "1 giờ", agent "60 phút". Lát 3 chặn thật mà lệch luật thì khóa nhầm trẻ. | Một file ca thử chung, cả ba bên cùng chạy. **Đang ở bước hỏi-đáp.** |
| 2 | Chuông, `server/ogk_server/ws.py` → `notify` | Đợi commit bằng hẹn giờ 0,3 giây. DB chậm hơn thì agent hỏi chưa thấy lệnh, chờ tới 60 giây. | Rung chuông sau commit (`after_commit` của SQLAlchemy), bỏ hẹn giờ. |
| 3 | Web polling, `RemoteProvider.tsx` + `routers/sync.py` | Mỗi tab, cứ 2,5 giây chạy khoảng chục truy vấn và trả toàn bộ trạng thái dù không đổi. | ETag từ "số bản thay đổi" trả 304; hoặc dùng chuông WebSocket cho web. |
| 4 | Agent đọc/ghi SQLite: `agent.py` → `decide`, `view`; `store.py`; `usage.py` → `flush` | Mỗi 3 giây khoảng 6 lần đọc + 1 lần ghi; Tray hỏi 5 giây một lần lại tính lại cỡ 10 truy vấn. Sổ tay chưa đặt `synchronous=NORMAL` (server có). `prune` chạy mỗi phút dù không có gì để xóa. | Cache chính sách theo `policy_version`, giữ tổng giây hôm nay trong RAM, thêm `synchronous=NORMAL`, chỉ `prune` khi sang ngày. |
| 5 | Dọn dữ liệu, `retention.py` | Tự động chỉ xóa `usage_events`. `requests` (lý do trẻ viết, tên miền xin mở), `audit`, `commands` giữ mãi (nút "Xóa toàn bộ dữ liệu" thì có xóa `requests`). Lọc theo `local_date` nhưng index bắt đầu bằng `child_id`. | Cần quyết định sản phẩm: có áp 90 ngày cho các bảng đó không (liên quan Quy định 4). Thêm index `local_date`. |
| 6 | Giới hạn tần suất, `ratelimit.py` | `defaultdict(deque)` không xóa key khi rỗng, mỗi IP/tên đăng nhập lạ để lại một mục. | Xóa key khi rỗng. Ưu tiên thấp. |
| 7 | Mỗi lệnh gọi `ack` hai lần | Server cho nhảy thẳng từ `sent` sang `applied`. | Giữ nguyên nếu UI vẫn muốn hiện đủ 3 nấc. |

Chưa cần làm ở quy mô gia đình: bảng tổng theo ngày thay cho cộng lại từ sự kiện; chạy nhiều tiến trình server.

## 8. Kiểm chứng cả luồng

- `agent/tests/test_e2e.py` dựng OGK-Server thật rồi chạy: ghép nối → phút lên dashboard → gửi lại không đếm trùng → đổi chính sách qua chuông → cộng giờ → xóa dữ liệu → thu hồi → trẻ tự gỡ.
- Số test hiện ghi trong README: web 166, server 94, agent 189.

## 9. Xem thêm

- [README.md](README.md): cách chạy và kịch bản thử 5 phút.
- [Architecture.md](Architecture.md): kiến trúc theo slide.
- [docs/bao-cao-web.md](docs/bao-cao-web.md): báo cáo kỹ thuật web.
- [agent/README.md](agent/README.md), [server/README.md](server/README.md): chi tiết từng phần.
