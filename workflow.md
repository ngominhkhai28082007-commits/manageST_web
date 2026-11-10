# Workflow tổng hợp của Giờ Xanh

> Lập ngày 2026-11-10, dựa trên nhánh `feature/agent-tray-ui` (commit `ef746b8`), sau khi đọc mã của `agent/`, `server/` và `web/`.
> Chỉ đọc mã, chưa chạy đo hiệu năng: các điểm ở mục 7 là nhận định, chưa phải số liệu đo.
> Chỉ vào file và **tên hàm** (không ghi số dòng) để tài liệu không lỗi thời mỗi lần sửa mã.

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

1. Phụ huynh đọc chính sách, tạo mã 6 số (hết hạn sau 10 phút): `server/ogk_server/routers/enroll.py` → `start`. Máy ở trạng thái `pending`.
2. Trẻ nhập mã: `enroll.py` → `claim`. Giới hạn 10 lần mỗi phút mỗi IP. Server trả nội dung đồng thuận (`content.py`) và một `claim_token`.
3. Trẻ **tự gõ "đồng ý"**: `agent/ogk_agent/enroll.py` → `is_agreement`, `pair`. Gõ gì khác hoặc để trống đều là không đồng ý.
4. Server nhận `consent`: `enroll.py` → `consent`. Đồng ý thì cấp token thiết bị **một lần** (chỉ lưu bản băm SHA-256), máy thành `online`. Không đồng ý vẫn được báo lên và ghi nhật ký.
5. Agent lưu token vào sổ tay, `state = active`: `agent/ogk_agent/store.py` → `save_credentials`.
6. Lệnh: `agent/ogk_agent/cli.py` → `_pair`. Tab trẻ giả lập trên web: `web/src/child/RemotePairingFlow.tsx`.

### 3.2 Đếm giờ (mỗi 10 giây)

1. Cảm biến đọc tên chương trình ở cửa sổ trước nhất và thời gian rảnh tay: `agent/ogk_agent/sensors/windows.py` → `sample`. Không đọc tiêu đề cửa sổ.
2. `agent/ogk_agent/agent.py` → `_sample_loop` → `record_sample`: nếu trẻ không rảnh tay thì cộng giây vào bảng `usage` (`usage.py` → `record`, `store.py` → `add_usage`). Mỗi lần cộng tối đa 3 chu kỳ, để máy ngủ đông không bị tính thành vài giờ.
3. `decide` → `policy.py` → `evaluate`: cho dùng, nhắc hoặc chặn. Thứ tự xét: hết quota → khung giờ khóa máy → quy tắc ứng dụng → nhắc.
4. `actions.py` → `LogOnlyActions.apply`: hiện chỉ ghi "đáng lẽ sẽ khóa máy".

### 3.3 Đồng bộ (mỗi 60 giây, hoặc ngay khi có chuông)

1. `agent.py` → `_sync_loop` → `sync_once`. Thất bại thì thử lại sau `min(60, 5 × 2^lần_lỗi)` giây.
2. **Heartbeat** `POST /events/heartbeat` (`server/ogk_server/routers/events.py` → `heartbeat`): server cập nhật `last_seen`, trả lệnh đang chờ (`sent`, `received`) và cờ `policyStale`.
3. **Làm lệnh** (`agent.py` → `_run_command`, `commands.py` → `apply_command`): báo `received` → áp dụng → báo `applied`. Lệnh đã áp dụng thì không làm lại (`store.py` → `was_applied`, `mark_applied`).
4. **Tải chính sách** nếu cũ: `GET /policy/agent` kèm ETag, chưa đổi thì 304 (`routers/policy.py` → `agent_policy`).
5. **Gửi sự kiện**: `usage.py` → `flush` đổi giây thành phút tròn, đưa vào hàng đợi `outbox`. `agent.py` → `_upload` gửi lô tối đa 500, tối đa 20 lô mỗi lần. Server bỏ sự kiện trùng nhờ `client_event_id` (`routers/events.py` → `ingest`) và chỉ xóa hàng đợi sau khi gửi xong.
6. Ứng dụng lạ lần đầu xuất hiện được thêm vào chính sách với nhóm "Chưa phân loại" để phụ huynh phân loại.
7. **Chuông**: `agent/ogk_agent/chime.py` → `listen` giữ WebSocket tới `/ws/agent` (`server/ogk_server/routers/agent_ws.py`), tự nối lại với thời gian chờ tăng dần tới 60 giây.

### 3.4 Phụ huynh đổi chính sách, cho thêm giờ, duyệt yêu cầu

1. **Đổi chính sách**: `routers/policy.py` → `put_policy`. Có đổi thì tăng số bản, ghi nhật ký từng thay đổi, tạo lệnh `policy`.
2. **Cho thêm giờ trực tiếp**: `routers/policy.py` → `grant_bonus` tạo lệnh `grant-time`.
3. **Duyệt yêu cầu của trẻ**: `routers/requests.py` → `approve` tạo lệnh `grant-time`, `open-app` hoặc `open-site`.
4. Mọi lệnh đều qua `services/commands.py` → `create`: ghi lệnh `sent`, rồi `server/ogk_server/ws.py` → `notify` rung chuông.
5. Agent nhận chuông → chạy lại luồng 3.3. Khi báo `applied`, server chạy `services/commands.py` → `apply_effects` (cộng `bonus_minutes`, sửa danh sách tên miền, ghi nhật ký).
6. **Giờ thưởng agent tự cộng**: server không tăng số bản chính sách khi cho thêm giờ, nên agent tự cộng vào sổ tay (`commands.py` → `grant-time`), và khi tải chính sách chỉ **nâng** giờ thưởng, không bao giờ hạ.
7. Trạng thái lệnh: `sent → received → applied | failed`, hoặc `cancelled`. Chỉ hủy được lệnh còn ở `sent`; chỉ gửi lại được lệnh `failed`.

### 3.5 Trẻ xin thêm giờ

1. Cửa sổ `agent/ogk_agent/tray/ui.py` → `RequestWindow` → `tray/client.py` → HTTP `127.0.0.1` kèm mã bí mật.
2. Cổng nội bộ `agent/ogk_agent/local_api.py`: `_authorize` kiểm tra `Host` đúng, **không có `Origin`** (chặn trang web), và mã bí mật; `_route` → `_child_request` kiểm tra loại yêu cầu (chỉ `time` và `revoke`), số phút 1 đến 1440, lý do không rỗng.
3. `agent.py` → `create_request` → `ServerClient.create_request` → `routers/requests.py` → `create`. Đang có yêu cầu xin giờ chờ thì trả 409. Ghi nhật ký.
4. Phụ huynh thấy yêu cầu ở web nhờ polling (3.8), bấm duyệt → luồng 3.4.
5. Tray nhận kết quả: hỏi trạng thái mỗi 5 giây, danh sách yêu cầu mỗi 20 giây (`tray/app.py` → `_poll_loop`), rồi hiện thông báo nhỏ.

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

### 3.7 Báo cáo và Màn hình minh bạch

1. Phụ huynh: `routers/reports.py` → `report`. **Ghi nhật ký trước** rồi mới trả dữ liệu, để trẻ thấy.
2. Trẻ: `routers/reports.py` → `transparency` (token thiết bị), phía agent `agent.py` → `transparency`, cửa sổ `tray/ui.py` → `TransparencyWindow`.
3. Cả hai gọi `services/reports.py` → `build_dashboard`: một truy vấn gom 30 ngày, rồi tính 1, 7, 30 ngày trong bộ nhớ. Danh sách `parentViews` là những lần phụ huynh đã xem.

### 3.8 Web hỏi lại trạng thái

1. `web/src/data/remote/RemoteProvider.tsx` → `sync`: cứ 2,5 giây (`POLL_MS`) hỏi `/sync/parent` hoặc `/sync/device`, tạm dừng khi tab ẩn.
2. Server dựng cả trạng thái bằng `server/ogk_server/routers/sync.py` → `build_state` (cùng một hàm cho phụ huynh và máy trẻ).
3. Ghi dữ liệu: `web/src/data/remote/calls.ts` đổi hành động giao diện thành lệnh REST. Giao diện cập nhật ngay (lạc quan), rồi thay bằng bản máy chủ trả về.
4. Tab "máy trẻ" của web còn **giả lập agent** (heartbeat mỗi 10 giây, chuông WebSocket): chỉ để bấm thử, không chặn gì thật.

### 3.9 Dọn dữ liệu

- Server: `server/ogk_server/retention.py` → `purge_loop` chạy lúc khởi động (`main.py`) rồi mỗi giờ; `purge_expired` xóa `usage_events` quá 90 ngày và ghi nhật ký.
- Agent: `store.py` → `prune`, gọi từ `usage.py` → `flush`, giữ 7 ngày.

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
| Lấy mẫu | 10 giây | `agent/ogk_agent/cli.py` (`--sample`) |
| Heartbeat | 60 giây | `cli.py` (`--heartbeat`) |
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
| 4 | Agent đọc/ghi SQLite: `agent.py` → `decide`, `view`; `store.py`; `usage.py` → `flush` | Mỗi 10 giây khoảng 6 lần đọc + 1 lần ghi; Tray hỏi 5 giây một lần lại tính lại cỡ 10 truy vấn. Sổ tay chưa đặt `synchronous=NORMAL` (server có). `prune` chạy mỗi phút dù không có gì để xóa. | Cache chính sách theo `policy_version`, giữ tổng giây hôm nay trong RAM, thêm `synchronous=NORMAL`, chỉ `prune` khi sang ngày. |
| 5 | Dọn dữ liệu, `retention.py` | Tự động chỉ xóa `usage_events`. `requests` (lý do trẻ viết, tên miền xin mở), `audit`, `commands` giữ mãi (nút "Xóa toàn bộ dữ liệu" thì có xóa `requests`). Lọc theo `local_date` nhưng index bắt đầu bằng `child_id`. | Cần quyết định sản phẩm: có áp 90 ngày cho các bảng đó không (liên quan Quy định 4). Thêm index `local_date`. |
| 6 | Giới hạn tần suất, `ratelimit.py` | `defaultdict(deque)` không xóa key khi rỗng, mỗi IP/tên đăng nhập lạ để lại một mục. | Xóa key khi rỗng. Ưu tiên thấp. |
| 7 | Mỗi lệnh gọi `ack` hai lần | Server cho nhảy thẳng từ `sent` sang `applied`. | Giữ nguyên nếu UI vẫn muốn hiện đủ 3 nấc. |

Chưa cần làm ở quy mô gia đình: bảng tổng theo ngày thay cho cộng lại từ sự kiện; chạy nhiều tiến trình server.

## 8. Kiểm chứng cả luồng

- `agent/tests/test_e2e.py` dựng OGK-Server thật rồi chạy: ghép nối → phút lên dashboard → gửi lại không đếm trùng → đổi chính sách qua chuông → cộng giờ → xóa dữ liệu → thu hồi → trẻ tự gỡ.
- Số test hiện ghi trong README: web 159, server 76, agent 189.

## 9. Xem thêm

- [README.md](README.md): cách chạy và kịch bản thử 5 phút.
- [Architecture.md](Architecture.md): kiến trúc theo slide.
- [docs/bao-cao-web.md](docs/bao-cao-web.md): báo cáo kỹ thuật web.
- [agent/README.md](agent/README.md), [server/README.md](server/README.md): chi tiết từng phần.
