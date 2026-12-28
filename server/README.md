# OGK-Server

Máy chủ của hệ thống quản lý thời gian sử dụng màn hình của trẻ em (theo `Architecture.md`, mục 3):
**FastAPI + Uvicorn**, lưu trữ **SQLite (WAL) + SQLAlchemy**, giao thức HTTPS, heartbeat 60 giây và
WebSocket cho lệnh gấp, có phân trang và giới hạn tần suất.

Giao diện web trong `web/` chạy được theo hai cách: bằng "máy chủ giả" trong trình duyệt (mặc định), hoặc nối vào máy chủ này
(`npm run dev:api`, xem `web/README.md`). API dùng **JSON camelCase** và cùng hình dạng dữ liệu với `types.ts` của web, nên giao diện
không phải đổi gì khi chuyển từ máy chủ giả sang máy chủ thật. Phần giải thích chi tiết nằm ở `docs/bao-cao-web.md`.

## Chạy thử

```bash
cd server
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe -e ".[dev]"      # Linux/macOS: .venv/bin/python

# chạy máy chủ (tạo ogk.db ở thư mục hiện tại)
OGK_DEV_MODE=1 .venv/Scripts/python.exe -m uvicorn ogk_server.main:create_app --factory --port 8000
# tài liệu API tương tác: http://127.0.0.1:8000/docs

# chạy test
.venv/Scripts/python.exe -m pytest
```

### Dữ liệu mẫu (seed)

```bash
OGK_DEV_MODE=1 .venv/Scripts/python.exe -m ogk_server.seed     # cùng thư mục và cùng OGK_DATABASE_URL với máy chủ
```

Tạo tài khoản `an.me` / `matkhau123`, trẻ Bé An với chính sách đầy đủ và 7 ngày số liệu. Chạy lại không tạo trùng. **Chỉ chạy khi bật `OGK_DEV_MODE`** (từ chối nếu không), và không bao giờ tự chạy lúc khởi động: tài khoản có mật khẩu công khai không được nằm trên máy chủ thật.

### Lệnh khẩn và tạm nghỉ

`POST /devices/{id}/lock` và `/unlock` (đề F4.2), `POST /devices/{id}/pause` (tạm nghỉ 2 giờ: bỏ giới hạn thời gian, ứng dụng và trang web bị chặn vẫn bị chặn) và `/resume` (kết thúc sớm). Mỗi lệnh ghi một dòng nhật ký trẻ đọc được và rung chuông để agent áp dụng trong vài giây.

### Nhiệm vụ có thưởng giờ

Phụ huynh: `POST /children/{id}/missions` `{title, minutes}`, `POST /missions/{id}/approve` (gửi lệnh `grant-time`), `POST /missions/{id}/return`, `DELETE /missions/{id}`. Máy trẻ: `GET /missions/mine`, `POST /missions/{id}/done`. Cả hai bên thấy cùng danh sách trong `/sync/*` (`missions`).

### Xác thực hai bước (TOTP)

`POST /auth/totp/setup` (tạo khóa, trả `secret` và `uri` otpauth), `POST /auth/totp/enable` `{code}` (bật khi mã đúng), `POST /auth/totp/disable` `{code}`. Lúc bật, máy chủ trả kèm 10 **mã dự phòng** (`backupCodes`, chỉ hiện lần đó; mỗi mã dùng một lần, chỉ lưu bản băm HMAC; `ogk_server/backup_codes.py`) để đăng nhập khi mất điện thoại; `POST /auth/totp/backup-codes` `{code}` (cần mã 6 số) tạo bộ mới và hủy bộ cũ; mã dự phòng cũng dùng được ở `totpCode` của đăng nhập và để tắt. Web vẽ mã QR từ `uri`. Khi đã bật, `POST /auth/login` và `/auth/google` cần thêm `totpCode`; thiếu thì trả 401 với `detail.code = "totp_required"`, sai thì `"totp_wrong"`. Viết bằng thư viện chuẩn theo RFC 6238 (`ogk_server/totp.py`).

### Quản trị viên (đề F5.6)

Vai trò `admin` chỉ xem được danh sách tài khoản kèm số trẻ, số máy (`GET /admin/accounts`), **không** xem dữ liệu của trẻ. Cấp hoặc bỏ quyền bằng dòng lệnh trên chính máy chủ, cùng `OGK_DATABASE_URL`:

```bash
.venv/Scripts/python.exe -m ogk_server.routers.admin an.me        # cấp quyền admin
.venv/Scripts/python.exe -m ogk_server.routers.admin an.me --bo   # bỏ quyền
```

### Bật TLS (bắt buộc khi chạy thật trong LAN hoặc VPS, đề F5.3)

Agent **không ghép nối qua `http://`** tới máy khác (chỉ cho phép `http://127.0.0.1` lúc phát triển), và **ghim chứng chỉ** lúc ghép nối: từ
đó chỉ tin đúng chứng chỉ đó, cả HTTPS lẫn kênh chuông `wss://`. Máy chủ giả mạo bị từ chối ngay trong bắt tay TLS, trước khi nhận được token.
Uvicorn dùng thư viện `ssl` của Python 3.12, mặc định **chỉ nói TLS 1.2 trở lên** (e2e `test_over_https_...` thử TLS 1.1 và bị từ chối).

**Cách nên dùng: CA riêng của gia đình.** Agent ghim CA, nên đổi hay gia hạn chứng chỉ máy chủ (do CA đó ký) không phải ghép nối lại.
Chạy trong Git Bash, ở thư mục `server/` (thư mục `tls/` đã nằm trong `.gitignore`); đổi `192.168.1.5` thành địa chỉ của máy chủ:

```bash
export MSYS_NO_PATHCONV=1   # Git Bash: để "/CN=..." không bị đổi thành đường dẫn
mkdir -p tls && cd tls
# 1. CA của gia đình: làm một lần. Giữ kỹ ca.key (ví dụ trên USB), đừng để trên máy chủ.
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650 -subj "/CN=Gio Xanh CA gia dinh" \
  -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign" -keyout ca.key -out ca.pem
# 2. Chứng chỉ máy chủ, đúng địa chỉ agent sẽ gọi (IP hoặc tên).
openssl req -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -subj "/CN=gioxanh" -keyout key.pem -out server.csr
printf "subjectAltName=IP:192.168.1.5,DNS:gioxanh.lan\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=serverAuth\n" > ext.cnf
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -days 825 -extfile ext.cnf -out cert.pem
cd ..
uvicorn ogk_server.main:create_app --factory --host 0.0.0.0 --port 8443 --ssl-keyfile tls/key.pem --ssl-certfile tls/cert.pem
```

Trên máy trẻ, chép `ca.pem` (công khai, không phải bí mật) rồi:
`python -m ogk_agent pair --server https://192.168.1.5:8443 --ca ca.pem`.

**Cách nhanh: chứng chỉ tự ký** (`openssl req -x509 ... -addext "subjectAltName=IP:192.168.1.5"`). Lấy dấu vân tay trên máy chủ bằng
`openssl x509 -noout -fingerprint -sha256 -in tls/cert.pem`, rồi trên máy trẻ chạy
`pair --server https://192.168.1.5:8443 --fingerprint "<dòng vừa in>"`. Không có `--fingerprint` thì agent in dấu vân tay nó thấy và hỏi
bố mẹ có giống không. Agent ghim chính chứng chỉ này, nên đổi chứng chỉ máy chủ thì phải gỡ rồi ghép nối lại.

Có thể đặt sau một reverse proxy (Caddy, nginx) lo chứng chỉ rồi chạy Uvicorn trên 127.0.0.1; khi đó ghép nối không có `--ca` thì agent
ghim chứng chỉ của reverse proxy (gia hạn chứng chỉ là phải ghép nối lại, nên `--ca` vẫn tốt hơn). Dashboard web gọi máy chủ theo
`VITE_API_URL`: dùng CA gia đình thì nhập `ca.pem` vào trình duyệt của bố mẹ (hoặc chấp nhận cảnh báo một lần).

## Cấu hình (biến môi trường)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OGK_DATABASE_URL` | `sqlite:///./ogk.db` | Cơ sở dữ liệu |
| `OGK_SECRET_KEY` | giá trị thử | Khóa ký token phụ huynh. **Bắt buộc đổi khi chạy thật**: nếu không bật `OGK_DEV_MODE` mà vẫn dùng khóa mặc định thì server từ chối khởi động |
| `OGK_TIMEZONE` | `Asia/Ho_Chi_Minh` | Múi giờ gia đình: quyết định "hôm nay", khung giờ ngủ |
| `OGK_RETENTION_DAYS` | `90` | Dữ liệu sử dụng tự xóa sau ngần này ngày |
| `OGK_DATA_KEY` | dẫn xuất từ `OGK_SECRET_KEY` | Khóa AES-256-GCM (base64 của 32 byte) mã hóa số điện thoại, email, tên phụ huynh, tên trẻ, tên máy trong cơ sở dữ liệu. **Chạy thật hãy đặt riêng và giữ kỹ: mất hay đổi khóa là mất các trường này** |
| `OGK_TOKEN_HOURS` | `12` | Hạn token đăng nhập |
| `OGK_DEVICE_ACCESS_MINUTES` | `15` | Hạn token truy cập của máy trẻ (đề F5.4); token làm mới sống tới khi thu hồi hoặc gỡ |
| `OGK_PAIRING_MINUTES` | `10` | Hạn mã ghép nối |
| `OGK_OFFLINE_AFTER_SECONDS` | `180` | Quá lâu không heartbeat thì máy hiện ngoại tuyến |
| `OGK_RATE_LIMIT_PER_MINUTE` | `300` | Số yêu cầu mỗi phút cho mỗi IP (0 là tắt) |
| `OGK_DEV_MODE` | tắt | Trả mã OTP trong phản hồi để thử mà không cần SMS. **Không bật khi chạy thật** |
| `OGK_CORS_ORIGINS` | `http://localhost:5173` | Địa chỉ dashboard được gọi API |

## Các nhóm API

Mọi lỗi trả về dạng `{"detail": ...}`. Phụ huynh dùng phiên phía máy chủ: web gửi cookie HttpOnly `ogk_session` (kèm header `X-CSRF-Token` khi ghi), công cụ gửi `Authorization: Bearer <mã phiên>`; `POST /auth/logout` hủy phiên; agent trên máy trẻ dùng token truy cập 15 phút (`Bearer ogka_...`), xin bằng token làm mới qua `POST /enroll/refresh` `{"refreshToken": "ogk_..."}`.

| Nhóm | Endpoint chính | Ai gọi |
|---|---|---|
| `/auth` | `register`, `login`, `google`, `password/forgot`, `password/verify`, `password/reset`, `me`, `totp/*`, `account/delete` (xóa tài khoản và dữ liệu của các con; cần mật khẩu và mã hai bước nếu bật) | phụ huynh |
| `/children`, `/devices` | danh sách, sửa, `DELETE /children/{id}/data` (xóa toàn bộ dữ liệu), thu hồi, gỡ máy | phụ huynh |
| `/enroll` | `start` → `claim` → `consent` (hai bên cùng đồng ý), `regenerate`, hủy | phụ huynh, và máy trẻ (claim, consent) |
| `/policy` | `GET/PUT /policy/{childId}`, `POST .../bonus`, `GET /policy/agent` (có ETag) | phụ huynh; agent |
| `/events` | `POST /events` (lô sự kiện, chống đếm trùng), `POST /events/heartbeat` | agent |
| `/commands` | `pending`, `{id}/ack` (agent); danh sách, `cancel`, `retry` (phụ huynh) | cả hai |
| `/requests` | trẻ gửi yêu cầu; phụ huynh `approve`, `reject`, `confirm-revoke` | cả hai |
| `/reports/{childId}`, `/transparency` | cùng một hàm dựng báo cáo cho cả hai bên | phụ huynh; agent |
| `/audit`, `/audit/views` | nhật ký phân trang; trẻ xem những lần phụ huynh đụng tới dữ liệu | phụ huynh; agent |
| `/sync/parent`, `/sync/device` | "Ảnh chụp trạng thái" đúng hình dạng AppState của web; phụ huynh mặc định nhận 7 ngày sử dụng (`?usageDays=`), trẻ nhận 30 ngày | web phụ huynh; web máy trẻ |
| `POST /devices/self/uninstall` | trẻ tự gỡ app, máy ngừng được quản lý ngay | máy trẻ |
| `POST /devices/self/uninstall-by-parent` | phụ huynh gõ mật khẩu (và mã hai bước) trên máy trẻ để gỡ; sai trả 400, quá 5 lần trả 429 | máy trẻ |
| `/ws/agent` | WebSocket báo "có lệnh mới" tới agent | agent |

## Những điều được bảo đảm trong mã (Quy định 4)

- **Hai bên cùng đồng ý.** Token thiết bị chỉ được cấp (một lần) khi trẻ tự đồng ý; chưa đồng ý thì máy không gửi được gì.
- **Thu hồi đồng thuận không bị chặn.** Yêu cầu thu hồi chỉ có đường `confirm-revoke`; `reject`/`approve` trả 409.
  Sau khi thu hồi hoặc gỡ, **mọi cuộc gọi của máy bị từ chối 403** (kể cả gửi sự kiện và giữ WebSocket): máy ngừng ghi ngay.
- **Trẻ thấy đúng những gì phụ huynh thấy.** `/reports` và `/transparency` gọi cùng `build_dashboard`.
- **Phụ huynh xem là để lại dấu vết.** Mở báo cáo hoặc nhật ký ghi một dòng vào audit *trước khi* trả dữ liệu;
  `/audit/views` cho trẻ xem những dòng đó. Xóa toàn bộ dữ liệu, đổi quota, đổi tên trẻ... cũng được ghi.
- **Dữ liệu tối thiểu.** Chỉ lưu tên ứng dụng, tên miền và số phút (schema từ chối trường lạ). Dữ liệu quá hạn tự xóa, việc xóa được ghi vào nhật ký.
- **Gỡ máy không làm mất dữ liệu của trẻ** (chỉ bỏ liên kết tới máy); muốn xóa dữ liệu thì dùng "Xóa toàn bộ dữ liệu".

## Bảo mật

- Mật khẩu (ít nhất 10 ký tự khi đặt) băm bằng scrypt; token phụ huynh là JWT HS256 có hạn, tự mất hiệu lực khi đổi mật khẩu (`token_epoch`).
- Số điện thoại, email, tên phụ huynh, tên trẻ và tên máy mã hóa AES-256-GCM khi lưu (`field_crypto.py`).
- Token làm mới của thiết bị là chuỗi ngẫu nhiên dài, chỉ lưu bản băm SHA-256; token truy cập là JWT 15 phút ký bằng khóa riêng cho thiết bị; mã OTP chỉ lưu bản băm và khóa sau 5 lần sai.
- Đăng nhập sai và "quên mật khẩu" trả cùng một thông điệp dù tài khoản có tồn tại hay không.
- Chống đoán: giới hạn 5 lần đăng nhập sai mỗi 15 phút cho mỗi chuỗi định danh gõ vào (tên đăng nhập hoặc số điện thoại), 10 lần nhập mã ghép nối mỗi phút cho mỗi IP, và giới hạn chung theo IP.
- Nhật ký kiểm toán lưu thêm IP của phụ huynh ở mỗi việc phụ huynh làm (chỉ phụ huynh thấy: có ở `/audit` và `/sync/parent`, hiện thành cột IP trên web; Màn hình minh bạch và `/sync/device` của trẻ không có trường này; không lưu IP của máy trẻ).
- Mọi truy vấn kiểm tra trẻ/máy thuộc đúng tài khoản; không thuộc thì trả 404 (không lộ có tồn tại).
- Tiêu đề bảo mật HTTP (`security_headers.py`) ở mọi trả lời: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` (máy chủ chỉ trả JSON), `Cache-Control: no-store`; `Strict-Transport-Security` khi kết nối là HTTPS (kể cả sau reverse proxy báo `X-Forwarded-Proto: https`). Riêng `/docs` và `/redoc` không có CSP và `no-store` vì tải mã từ CDN.
- Trang web có CSP riêng, chèn lúc build vào `index.html` (`web/csp.ts`): chỉ tải mã, font, ảnh từ chính trang; font Be Vietnam Pro đóng gói cùng ứng dụng (không gọi Google Fonts); chỉ gọi tới chính trang và tới máy chủ OGK. Khi web chạy sau reverse proxy hay máy chủ tĩnh, nên thêm tiêu đề HTTP tương ứng để có cả `frame-ancestors` (thẻ `<meta>` không hỗ trợ chỉ thị này): `npm run preview` đã gửi sẵn bộ tiêu đề đó (`securityHeaders()` trong `web/csp.ts`).
- Hạn lưu 90 ngày (`OGK_RETENTION_DAYS`) áp cho sự kiện sử dụng, nhiệm vụ đã xong, yêu cầu, lệnh, bản ghi xóa dữ liệu và nhật ký truy cập (`retention.py`).
- Xóa tài khoản (`POST /auth/account/delete`) xóa luôn dữ liệu của các con (trẻ, máy, chính sách, sự kiện, yêu cầu, lệnh, nhật ký); máy trẻ đang được quản lý nhận chuông thu hồi và ngừng ghi ngay.

## Cơ sở dữ liệu và migration (Alembic)

Lược đồ do Alembic quản lý (`ogk_server/migrations/`, cấu hình ở `alembic.ini`). Máy chủ tự đưa cơ sở dữ liệu lên bản mới nhất lúc khởi động (`db.init_db` gọi `migrate.upgrade`): cơ sở dữ liệu mới thì chạy mọi migration, cơ sở dữ liệu có từ trước Alembic (không có bảng `alembic_version`) thì được vá lược đồ cũ một lần (`legacy.py`) rồi đánh dấu là bản mới nhất.

Khi sửa `models.py`, viết migration trong thư mục `server/` rồi đọc lại bản sinh ra trước khi commit (test `test_a_new_database_is_built_by_the_migrations_and_matches_the_models_exactly` sẽ đỏ nếu quên):

```
alembic revision --autogenerate -m "mô tả ngắn"
alembic upgrade head      # áp dụng bằng tay (không bắt buộc, máy chủ tự làm khi khởi động)
alembic current           # đang ở bản nào
```

Địa chỉ cơ sở dữ liệu lấy từ `OGK_DATABASE_URL` như khi chạy máy chủ. Trước khi nâng cấp cơ sở dữ liệu thật, sao lưu tệp `.db` (và `-wal`, `-shm` nếu có).

## Chưa làm (ghi rõ để khỏi hiểu nhầm)

- Giao diện web đã nối được vào máy chủ (`npm run dev:api`), nhưng tab máy trẻ trong web chỉ **mô phỏng** agent (heartbeat, nhận lệnh, báo số phút); không chặn gì thật. Chặn thật là việc của OGK-Agent (`agent/README.md`).
- Đăng nhập Google chưa kiểm tra `id_token` do Google ký nên chỉ dùng được khi bật `OGK_DEV_MODE` (chạy thật trả 403); gửi SMS mã xác minh chưa có (chế độ phát triển trả mã trực tiếp).
- Giới hạn tần suất nằm trong bộ nhớ nên chỉ đúng khi chạy một tiến trình.
