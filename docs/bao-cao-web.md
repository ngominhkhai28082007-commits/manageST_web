# Báo cáo kỹ thuật: web Giờ Xanh và cách nó nói chuyện với máy chủ

Tài liệu này giải thích **bằng lời** (không dán mã) cách phần web của hệ thống quản lý thời gian sử dụng màn hình của trẻ chạy, các cách chạy nó, cách nó trao đổi với máy chủ OGK-Server, dữ liệu nằm ở đâu, và các kiến thức mạng máy tính được dùng (HTTP, REST API, HTTPS/TLS, CORS, token, polling, heartbeat, WebSocket, socket), kể cả chuyện đăng nhập, SMS và mã OTP.

Tất cả những gì nói ở đây **đúng với mã hiện có trong kho**. Chỗ nào chưa làm hoặc đang làm giả thì có ghi rõ ở mục 12.

## Mục lục

1. Bức tranh tổng thể
2. Bản đồ thư mục
3. Tất cả các cách chạy
4. Luồng chạy của chương trình
5. Web gọi máy chủ như thế nào: danh sách API và màn hình nào gọi API nào
6. Dữ liệu nằm ở đâu và sống bao lâu
7. Kiến thức mạng máy tính được dùng ở đâu
8. Socket, WebSocket, heartbeat và polling: dùng khi nào, dùng ra sao
9. Đăng nhập, phiên làm việc và token
10. Quên mật khẩu: SMS và mã OTP
11. Ghép nối thiết bị, đồng thuận và lệnh xuống máy trẻ
12. Những gì chưa làm hoặc đang làm giả
13. Phụ lục: bảng tra nhanh

---

## 1. Bức tranh tổng thể

Hệ thống có ba thành phần nói chuyện với nhau:

| Thành phần | Là gì | Chạy ở đâu | Nói chuyện với ai |
|---|---|---|---|
| **Web phụ huynh** | Trang web React để bố mẹ đặt quota, duyệt yêu cầu, xem báo cáo | Trình duyệt của bố mẹ | Chỉ nói chuyện với máy chủ |
| **Web máy trẻ** | Màn hình Windows "giả lập" trong trình duyệt: đồng hồ ở khay, xin thêm giờ, Màn hình minh bạch. Trong bản web, tab này **đóng vai agent** (báo "còn sống", nhận lệnh, báo số phút đã dùng) | Một tab khác của trình duyệt | Chỉ nói chuyện với máy chủ |
| **OGK-Server** | Máy chủ FastAPI giữ toàn bộ dữ liệu thật trong SQLite | Máy chủ gia đình (LAN) hoặc VPS | Với cả hai bên web |

Điều quan trọng cần nhớ: **hai bên web không bao giờ nói chuyện trực tiếp với nhau**. Mọi thứ đi qua máy chủ. Phụ huynh bấm "Duyệt" ở tab này, máy chủ ghi lại, rồi tab của trẻ hỏi máy chủ và thấy kết quả. Giống như hai người không gọi điện cho nhau mà cùng nhắn vào một bảng thông báo đặt ở nhà người thứ ba.

Web có **hai chế độ chạy**:

- **Chế độ bấm thử (không máy chủ):** mọi dữ liệu nằm trong trình duyệt (bộ nhớ `localStorage`), có một "máy chủ giả" viết bằng TypeScript. Không cần cài gì thêm ngoài Node. Dùng để trình bày giao diện, và mọi bài kiểm thử tự động của phần dữ liệu chạy ở chế độ này.
- **Chế độ nối máy chủ thật:** web gọi OGK-Server qua mạng. Dữ liệu nằm trong cơ sở dữ liệu của máy chủ. Đây là chế độ mà các mục 5 tới 11 mô tả.

Web biết đang ở chế độ nào nhờ một biến cấu hình duy nhất là địa chỉ máy chủ (`VITE_API_URL`). Có biến này thì dùng máy chủ thật, không có thì dùng máy chủ giả. Toàn bộ các màn hình giống hệt nhau ở cả hai chế độ, vì cả hai cùng cung cấp dữ liệu theo **một hình dạng chung** (gọi là AppState, gồm: trẻ, thiết bị, chính sách, số phút sử dụng theo ngày, yêu cầu, lệnh, nhật ký, xóa dữ liệu, tài khoản).

---

## 2. Bản đồ thư mục

| Đường dẫn | Nội dung |
|---|---|
| `web/src/main.tsx` | Điểm bắt đầu của web. Chọn kho dữ liệu theo chế độ |
| `web/src/App.tsx` | Danh sách các địa chỉ trang (route) và trang nào hiện ở đâu |
| `web/src/areas.tsx` | Bọc hai "khu": khu phụ huynh và khu máy trẻ, mỗi khu một kho dữ liệu riêng khi chạy với máy chủ thật |
| `web/src/api/` | Lớp gọi mạng: địa chỉ máy chủ, hàm gọi HTTP, nơi lưu token trong trình duyệt |
| `web/src/data/` | Kho dữ liệu giả (reducer, selector, kiểm tra dữ liệu, lưu `localStorage`) |
| `web/src/data/remote/` | Kho dữ liệu nối máy chủ thật: hỏi định kỳ, gửi hành động, agent, WebSocket |
| `web/src/auth/` | Các màn đăng nhập, đăng ký, Google, quên mật khẩu, nhập mã, đặt mật khẩu mới |
| `web/src/parent/` | Dashboard phụ huynh |
| `web/src/child/` | Màn hình máy trẻ, màn ghép nối |
| `web/src/pages/` | Trang giới thiệu (landing), trang chọn bên, trang Chính sách công khai |
| `server/ogk_server/` | Máy chủ: cấu hình, bảo mật, các router API, dịch vụ nghiệp vụ, WebSocket |
| `server/tests/` | Kiểm thử máy chủ |
| `Architecture.md` | Kiến trúc gốc của đề bài |

---

## 3. Tất cả các cách chạy

### 3.1. Chuẩn bị

Cần **Node.js** cho web, và **Python 3.12 trở lên** cho máy chủ. Máy chủ được cài trong một môi trường ảo riêng (thư mục `server/.venv`) để không lẫn với Python của máy.

### 3.2. Cách A: chỉ web, dữ liệu giả (không cần máy chủ)

1. Vào thư mục `web`, chạy lệnh `npm install` lần đầu.
2. Chạy `npm run dev`. Vite (công cụ phát triển web) mở cổng **5173**.
3. Mở `http://localhost:5173`. Trang đầu là trang giới thiệu; vào `/vao` để chọn "Dashboard phụ huynh" hoặc "Máy của trẻ".
4. Tài khoản mẫu có sẵn: tên đăng nhập `an.me` hoặc số `0912 345 678`, mật khẩu `matkhau123`.
5. Mở **hai tab cạnh nhau** (một tab phụ huynh, một tab máy trẻ): bấm bên này thì bên kia đổi, vì hai tab dùng chung `localStorage` và trình duyệt báo cho tab kia biết khi dữ liệu đổi.
6. Muốn bắt đầu lại từ dữ liệu mẫu: nút "Đặt lại dữ liệu mẫu" trong Công cụ demo ở tab máy trẻ.

Trong chế độ này, đồng hồ là **giả**: ngày giả định là thứ Năm 22/10/2026, 20:30, và Công cụ demo có nút nhảy giờ (tới 20:50, tới 21:05 giờ ngủ) để trình bày tình huống hết giờ.

### 3.3. Cách B: web nối máy chủ thật (hai cửa sổ dòng lệnh)

**Cửa sổ 1: máy chủ.**

1. Vào thư mục `server`. Tạo môi trường ảo bằng `uv venv .venv --python 3.12`, rồi cài máy chủ cùng công cụ kiểm thử bằng `uv pip install` với tùy chọn `-e ".[dev]"`.
2. Chạy bằng `python -m uvicorn ogk_server.main:create_app --factory --port 8000` (Windows: dùng `.venv/Scripts/python.exe`).
3. Đặt biến môi trường `OGK_DEV_MODE=1` nếu muốn thử quên mật khẩu mà không có SMS thật (xem mục 10). **Không bật khi chạy thật.**
4. Máy chủ tự tạo file cơ sở dữ liệu `ogk.db` (cùng hai file phụ `-wal` và `-shm` của chế độ WAL) ở thư mục đang đứng.
5. Tài liệu API tự sinh, bấm thử được ngay trên trình duyệt, ở địa chỉ `http://127.0.0.1:8000/docs`. Kiểm tra máy chủ sống: `http://127.0.0.1:8000/healthz` trả "ok".

**Cửa sổ 2: web.**

1. Vào thư mục `web`, chạy `npm run dev:api`. Lệnh này chạy Vite ở chế độ "api", nên đọc file `web/.env.api` có dòng địa chỉ máy chủ `http://127.0.0.1:8000`.
2. Mở `http://localhost:5173` (phải đúng là `localhost`, vì máy chủ chỉ cho phép địa chỉ này gọi API, xem mục CORS ở 7.5).
3. Bấm "Tạo tài khoản", đăng ký, thêm thiết bị, lấy mã ghép nối.
4. Mở tab thứ hai tại `/may-tre/ghep-noi`, nhập mã, đồng ý. Tab này giữ token thiết bị và bắt đầu đóng vai agent.

Chế độ này không có dữ liệu mẫu: tài khoản trống, không có trẻ nào, cho tới khi bạn tự thêm. Muốn có số liệu để xem biểu đồ, dùng Công cụ demo ở tab máy trẻ ("Cộng 15 phút sử dụng"): nút này gửi sự kiện sử dụng lên máy chủ y như agent thật sẽ làm.

### 3.4. Cách C: đóng gói web để chạy thật

- `npm run build` và `npm run build:api` tạo thư mục `dist` gồm file tĩnh (HTML, JS, CSS). Hai lệnh khác nhau ở chỗ lệnh sau "ghi cứng" địa chỉ máy chủ vào bản đóng gói.
- `npm run preview` chạy thử bản đã đóng gói.
- Thư mục `dist` có thể đặt lên bất kỳ máy chủ web tĩnh nào (nginx, Caddy, hoặc chính máy chủ gia đình). Máy chủ web này cần trả về `index.html` cho mọi đường dẫn lạ để các địa chỉ như `/phu-huynh/tong-quan` mở thẳng được.

### 3.5. Cách D: bật HTTPS (TLS)

Kiến trúc yêu cầu TLS 1.2 trở lên. Có hai cách:

1. **Uvicorn tự làm TLS:** chạy máy chủ với tùy chọn chỉ vào file khóa riêng và file chứng chỉ (`--ssl-keyfile`, `--ssl-certfile`), thường ở cổng 8443.
2. **Reverse proxy (khuyên dùng):** đặt Caddy hoặc nginx phía trước lo chứng chỉ (Caddy tự xin chứng chỉ miễn phí), còn Uvicorn chỉ chạy ở `127.0.0.1`.

Khi bật HTTPS cần nhớ ba việc: địa chỉ máy chủ trong web đổi thành `https://...`; WebSocket tự đổi thành `wss://` (mã web đã tự đổi `http` thành `ws` và `https` thành `wss`); và danh sách nguồn được phép gọi API (`OGK_CORS_ORIGINS`) phải ghi đúng địa chỉ mới của web. Trang web tải bằng HTTPS **không được** gọi API bằng HTTP thường (trình duyệt chặn, gọi là "mixed content").

### 3.6. Cách E: chạy kiểm thử

- Web: `npm test` (chạy 136 bài kiểm thử cho dữ liệu, kiểm tra nhập liệu, ánh xạ hành động sang lệnh gọi API), `npm run lint` (kiểm tra mã), và `npm run build` (kiểm tra kiểu TypeScript trước khi đóng gói).
- Máy chủ: chạy `pytest` trong thư mục `server`. Các bài kiểm thử dùng cơ sở dữ liệu trong bộ nhớ và **đồng hồ giả** (để "tua" thời gian thử chuyện hết hạn mã, dọn dữ liệu quá 90 ngày).

### 3.7. Các biến cấu hình của máy chủ

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `OGK_DATABASE_URL` | file `ogk.db` ở thư mục hiện tại | Nơi cơ sở dữ liệu SQLite nằm |
| `OGK_SECRET_KEY` | một giá trị thử | Khóa bí mật để ký token đăng nhập. **Bắt buộc đổi khi chạy thật** |
| `OGK_TIMEZONE` | Asia/Ho_Chi_Minh | Múi giờ của gia đình, quyết định "hôm nay" là ngày nào và khung giờ ngủ tính theo giờ nào |
| `OGK_RETENTION_DAYS` | 90 | Số ngày giữ dữ liệu sử dụng |
| `OGK_TOKEN_HOURS` | 12 | Thời hạn của token đăng nhập |
| `OGK_PAIRING_MINUTES` | 10 | Thời hạn của mã ghép nối |
| `OGK_OTP_MINUTES` | 5 | Thời hạn của mã OTP quên mật khẩu |
| `OGK_OFFLINE_AFTER_SECONDS` | 180 | Quá ngần này giây không báo về thì máy hiện "ngoại tuyến" |
| `OGK_RATE_LIMIT_PER_MINUTE` | 300 | Số yêu cầu tối đa mỗi phút cho mỗi địa chỉ IP |
| `OGK_DEV_MODE` | tắt | Trả mã OTP trong phản hồi (thay SMS) |
| `OGK_CORS_ORIGINS` | `http://localhost:5173` | Các địa chỉ web được phép gọi API |

Khi trình bày, nên chạy máy chủ với `OGK_OFFLINE_AFTER_SECONDS` nhỏ (ví dụ 30) để thấy máy chuyển sang "ngoại tuyến" nhanh sau khi bấm "Cho máy trẻ ngoại tuyến".

### 3.8. Kịch bản trình bày gợi ý (chế độ máy chủ thật)

1. Đăng ký tài khoản phụ huynh.
2. Thêm thiết bị: nhập thông tin trẻ, đọc và đồng ý, nhận mã 8 ký tự.
3. Ở tab thứ hai, nhập mã, đọc, đồng ý. Tab phụ huynh tự chuyển sang "Đã ghép nối thành công" mà không cần tải lại.
4. Ở tab máy trẻ, mở Công cụ demo, bấm "Cộng 15 phút sử dụng" vài lần. Tab phụ huynh thấy "Đã dùng hôm nay" tăng và biểu đồ có số liệu.
5. Máy trẻ bấm "Xin thêm giờ". Tab phụ huynh thấy yêu cầu, bấm "Duyệt". Chỉ khoảng một giây sau, lệnh tới máy trẻ (nhờ WebSocket) và đã áp dụng.
6. Phụ huynh mở Báo cáo. Ở Nhật ký, dòng "Xem báo cáo" xuất hiện và trẻ thấy được dòng này trong Màn hình minh bạch.
7. Thử thu hồi đồng thuận từ phía trẻ để thấy máy ngừng ghi ngay.

---

## 4. Luồng chạy của chương trình

### 4.1. Khi mở trang (web)

1. Trình duyệt tải `index.html`, rồi tải file JS đã đóng gói. Điểm bắt đầu là `main.tsx`.
2. `main.tsx` kiểm tra có địa chỉ máy chủ hay không. **Không có:** bọc cả ứng dụng trong kho dữ liệu giả. **Có:** không bọc gì ở đây, vì mỗi khu sẽ tự có kho riêng.
3. `App.tsx` dựng bộ định tuyến (router). Các địa chỉ chia làm các nhóm: trang công khai (`/`, `/vao`, `/chinh-sach`), **khu phụ huynh** (đăng nhập, đăng ký, quên mật khẩu, `/phu-huynh/...`), và **khu máy trẻ** (`/may-tre`, `/may-tre/ghep-noi`).
4. Khi vào khu phụ huynh hoặc khu máy trẻ ở chế độ máy chủ thật, `areas.tsx` bọc các trang bằng một **RemoteProvider** (kho dữ liệu nối máy chủ). Hai khu có hai kho riêng, vì mỗi bên có "chìa khóa" riêng: phụ huynh có token đăng nhập, máy trẻ có token thiết bị.
5. RemoteProvider kiểm tra trình duyệt có lưu chìa khóa không:
   - **Không có:** coi như chưa đăng nhập (hoặc chưa ghép nối), hiện trang bình thường. Màn hình phụ huynh sẽ tự đưa về trang Đăng nhập.
   - **Có:** hiện chữ "Đang tải dữ liệu…", gọi máy chủ lấy trạng thái đầu tiên. Gọi xong mới hiện trang (để không bị nháy ra trang Đăng nhập một chút). Nếu không gọi được máy chủ, hiện thẻ "Không kết nối được máy chủ" kèm nút "Thử lại".

### 4.2. Cách web đọc dữ liệu (hỏi định kỳ)

1. Cứ **2,5 giây một lần** (và ngay khi người dùng quay lại tab), kho gọi một API duy nhất: phía phụ huynh là `GET /sync/parent`, phía máy trẻ là `GET /sync/device`.
2. Máy chủ trả về **toàn bộ trạng thái** mà bên đó được phép thấy, đúng hình dạng mà giao diện cần: trẻ, thiết bị, chính sách, số phút sử dụng theo ngày và theo ứng dụng, yêu cầu, lệnh, nhật ký, xóa dữ liệu, và mã ghép nối đang chờ (chỉ phía phụ huynh).
3. Giờ trong trạng thái là **giờ địa phương của gia đình, không có chữ Z** (ví dụ 13:08), còn trong cơ sở dữ liệu giờ lưu theo UTC. Máy chủ lo việc đổi, để web không phải biết múi giờ.
4. Kho so sánh bản mới với bản cũ, **giữ nguyên các phần không đổi** (kỹ thuật chia sẻ cấu trúc). Nhờ vậy màn hình không vẽ lại vô ích, và các nơi đang giữ bản nháp (ví dụ đang sửa dở lịch tuần) không tưởng rằng dữ liệu vừa bị thay.
5. Nếu lần hỏi trả về 401 (token hết hạn hoặc bị hủy), kho xóa chìa khóa và đưa người dùng về trạng thái chưa đăng nhập. Nếu lỗi do mạng, hiện dòng "Mất kết nối với máy chủ, đang thử lại…" và giữ nguyên dữ liệu cũ trên màn hình.
6. Có một điểm tinh tế về **quyền riêng tư**: mặc định phụ huynh chỉ nhận **7 ngày** sử dụng (đủ cho Tổng quan). Muốn xem 30 ngày phải mở Báo cáo, và việc mở Báo cáo đã được máy chủ ghi vào nhật ký cho trẻ thấy. Không có đường nào lấy nhiều dữ liệu hơn mà không để lại dấu vết.

### 4.3. Cách web ghi dữ liệu (bấm một nút)

Lấy ví dụ phụ huynh bấm "Duyệt 30 phút":

1. Trang gọi một hành động có tên, ví dụ "duyệt yêu cầu" kèm mã yêu cầu và số phút. Mọi thay đổi dữ liệu trong web đều đi qua một danh sách hành động có tên như vậy.
2. Kho chuyển hành động thành **một lệnh gọi API**: ở đây là `POST /requests/{mã}/approve` với nội dung số phút (và lời nhắn nếu có). Việc ánh xạ này nằm trong `data/remote/calls.ts` và có bài kiểm thử riêng.
3. Kho **cập nhật giao diện ngay** bằng cách chạy hành động trên bản sao trong bộ nhớ (gọi là cập nhật lạc quan), để người dùng thấy phản hồi tức thì.
4. Kho gửi lệnh gọi lên máy chủ (kèm token trong header `Authorization`).
5. Máy chủ kiểm tra quyền, kiểm tra dữ liệu, ghi cơ sở dữ liệu, tạo lệnh xuống máy trẻ, ghi nhật ký, rồi trả kết quả.
6. Xong, kho **hỏi lại trạng thái từ máy chủ** và thay bản lạc quan bằng bản thật. Nếu máy chủ từ chối (ví dụ yêu cầu đã được xử lý ở nơi khác), bản của máy chủ thắng, giao diện tự trở về đúng, và hiện một dòng báo lỗi dễ hiểu bằng tiếng Việt.
7. Trong lúc có thay đổi đang gửi, các lần hỏi định kỳ bị bỏ qua để màn hình không giật lùi.

Hai nhóm hành động **không** cập nhật lạc quan, vì kết quả do máy chủ quyết định: tạo mã ghép nối (mã 8 ký tự do máy chủ sinh) và các nút số liệu của Công cụ demo (tên ứng dụng mới do máy chủ nhận diện).

### 4.4. Luồng bên máy chủ cho một yêu cầu

1. Yêu cầu HTTP tới Uvicorn (máy chủ ASGI). Uvicorn giao cho ứng dụng FastAPI.
2. **Middleware giới hạn tần suất** chạy đầu tiên: mỗi địa chỉ IP tối đa 300 yêu cầu mỗi phút. Vượt thì trả 429 kèm header `Retry-After`.
3. **Middleware CORS** kiểm tra nguồn gốc của trang gọi (xem 7.5).
4. FastAPI chọn **router** theo đường dẫn và phương thức.
5. **Phụ thuộc xác thực** chạy: đọc header `Authorization: Bearer ...`. Token dạng JWT là của phụ huynh; token bắt đầu bằng `ogk_` là của thiết bị. Sai loại token thì trả 401.
6. **Kiểm tra dữ liệu vào** bằng Pydantic. Sai hình dạng hoặc có trường lạ thì trả 422. Trường lạ bị từ chối là chủ ý, để máy chủ không bao giờ nhận thêm dữ liệu ngoài những gì đã công bố.
7. Router gọi **dịch vụ nghiệp vụ** (chính sách, lệnh, thiết bị, báo cáo) và truy vấn cơ sở dữ liệu qua SQLAlchemy. Mọi truy vấn đều kiểm tra "trẻ này, máy này có thuộc tài khoản đang gọi không"; không thuộc thì trả 404 (không tiết lộ là có tồn tại).
8. Mỗi yêu cầu dùng **một phiên cơ sở dữ liệu**: thành công thì commit toàn bộ, có lỗi thì hoàn tác toàn bộ. Nhờ vậy một thao tác ghi nhiều bảng (ví dụ duyệt yêu cầu: sửa yêu cầu, tạo lệnh, ghi nhật ký) hoặc xong cả hoặc không gì cả.
9. Phản hồi được chuyển thành JSON (khóa viết kiểu `camelCase` để khớp với web) và gửi về.

### 4.5. Khi máy chủ khởi động và chạy nền

- Lúc khởi động (hàm "lifespan"), máy chủ tạo các bảng nếu chưa có, ghi nhớ vòng lặp sự kiện (để hàm đồng bộ đẩy được tin qua WebSocket), và chạy **một tác vụ nền** dọn dữ liệu sử dụng quá 90 ngày: một lần lúc khởi động, rồi mỗi giờ một lần. Mỗi lần dọn có xóa dữ liệu của trẻ nào thì ghi một dòng nhật ký "Xóa dữ liệu cũ" để trẻ thấy.

---

## 5. Web gọi máy chủ như thế nào

### 5.1. Quy ước chung

- Giao thức: **HTTP** (hoặc HTTPS khi bật TLS). Dữ liệu trao đổi: **JSON**, mã hóa UTF-8, nên tiếng Việt có dấu đi qua bình thường.
- Phương thức theo ý nghĩa: **GET** đọc, **POST** tạo hoặc thực hiện một việc, **PUT** thay toàn bộ (lưu chính sách), **PATCH** sửa một phần (đổi tên trẻ), **DELETE** xóa.
- Token đi trong header `Authorization` với dạng "Bearer" kèm chuỗi token. **Không** dùng cookie.
- Lỗi trả về dạng `{"detail": ...}`: lỗi nghiệp vụ là một câu tiếng Việt, lỗi kiểm tra dữ liệu là danh sách. Lớp `api/http.ts` của web đổi mọi lỗi thành một câu tiếng Việt đọc được, kể cả khi không kết nối được máy chủ.

### 5.2. Mã trạng thái và web xử lý ra sao

| Mã | Nghĩa | Web làm gì |
|---|---|---|
| 200, 201 | Thành công / đã tạo | Tiếp tục, hỏi lại trạng thái |
| 204 | Thành công, không có nội dung | Như trên |
| 304 | Không đổi (dành cho agent thật, nhờ ETag) | Dùng bản đang giữ |
| 401 | Chưa đăng nhập, token sai hoặc hết hạn | Xóa chìa khóa, về trạng thái chưa đăng nhập |
| 403 | Máy đã bị thu hồi hoặc gỡ | Dừng agent, hiện "đã thu hồi" |
| 404 | Không có (hoặc không thuộc tài khoản này) | Báo lỗi |
| 409 | Xung đột (đã xử lý rồi, trùng yêu cầu...) | Báo lỗi, bản máy chủ thắng |
| 410 | Mã ghép nối hết hạn | Báo "nhờ bố mẹ tạo mã mới" |
| 422 | Dữ liệu chưa hợp lệ | Báo lỗi ở ô tương ứng hoặc câu chung |
| 429 | Quá nhiều yêu cầu | Báo "thử lại sau" |
| 5xx | Máy chủ gặp sự cố | Báo "thử lại sau" |

### 5.3. Phía phụ huynh: màn hình hoặc thao tác nào gọi API nào

| Màn hình hoặc thao tác | API | Ghi chú |
|---|---|---|
| Đăng ký | `POST /auth/register` | Nhận token, vào thẳng bước Thêm thiết bị |
| Đăng nhập | `POST /auth/login` | Nhận token |
| Tiếp tục với Google | `POST /auth/google` | Xem mục 9.5 |
| Quên mật khẩu, bước 1 | `POST /auth/password/forgot` | Tạo và gửi mã OTP |
| Nhập mã, bước 2 | `POST /auth/password/verify` | Nhận "reset token" |
| Đặt mật khẩu mới, bước 3 | `POST /auth/password/reset` | Đổi mật khẩu |
| Mọi màn phụ huynh (đọc dữ liệu) | `GET /sync/parent` | Mỗi 2,5 giây |
| Thêm thiết bị, tạo mã | `POST /enroll/start` | Có cờ "phụ huynh đã đồng ý" |
| Tạo mã mới / Hủy ghép nối | `POST /enroll/{mã máy}/regenerate`, `DELETE /enroll/{mã máy}` | |
| Báo cáo | `GET /reports/{mã trẻ}?range=7` hoặc `30` | **Ghi nhật ký "Xem báo cáo"** |
| Nhật ký truy cập | `GET /audit?childId=...` | **Ghi nhật ký "Xem nhật ký truy cập"** |
| Duyệt / Từ chối yêu cầu | `POST /requests/{mã}/approve`, `.../reject` | |
| Xác nhận thu hồi đồng thuận | `POST /requests/{mã}/confirm-revoke` | Chỉ có đường xác nhận, không có đường từ chối |
| Lưu quota, lịch tuần, ứng dụng, tên miền | `PUT /policy/{mã trẻ}` | Gửi lệnh "policy" xuống máy trẻ |
| Cho thêm giờ | `POST /policy/{mã trẻ}/bonus` | Tạo lệnh "cộng giờ" |
| Hủy / Gửi lại lệnh | `POST /commands/{mã}/cancel`, `.../retry` | |
| Đổi tên, năm sinh của trẻ | `PATCH /children/{mã}` | |
| Xóa toàn bộ dữ liệu của trẻ | `DELETE /children/{mã}/data` | Máy chủ xóa ngay, máy trẻ xóa khi nhận lệnh |
| Thu hồi đồng thuận từ phía phụ huynh | `POST /devices/{mã}/revoke` | Máy ngừng ghi ngay |
| Gỡ thiết bị khỏi tài khoản | `DELETE /devices/{mã}` | |

### 5.4. Phía máy trẻ: màn hình hoặc thao tác nào gọi API nào

| Màn hình hoặc thao tác | API | Token dùng |
|---|---|---|
| Nhập mã ghép nối | `POST /enroll/claim` | Chưa có (chưa ghép nối) |
| Bấm "Mình đồng ý" hoặc "Không đồng ý" | `POST /enroll/consent` | Mã tạm (claim token) |
| Mọi màn của máy trẻ (đọc dữ liệu) | `GET /sync/device` | Token thiết bị |
| Báo "còn sống", hỏi lệnh (agent) | `POST /events/heartbeat` | Token thiết bị |
| Xác nhận lệnh đã nhận và đã áp dụng | `POST /commands/{mã}/ack` | Token thiết bị |
| Xin thêm giờ, xin mở ứng dụng, xin mở trang web, yêu cầu thu hồi | `POST /requests` | Token thiết bị |
| Hủy yêu cầu đã gửi | `POST /requests/{mã}/cancel` | Token thiết bị |
| Tự gỡ app | `POST /devices/self/uninstall` | Token thiết bị |
| Báo số phút đã dùng (Công cụ demo giả vai agent) | `POST /events` | Token thiết bị |
| Nghe "chuông" có lệnh mới | WebSocket `/ws/agent` | Token thiết bị |

### 5.5. API có sẵn nhưng web chưa dùng

Máy chủ còn một số API dành cho **OGK-Agent thật** (đã có lát 1 ở thư mục `agent/`, xem `agent/README.md`) hoặc để tiện thử: `GET /policy/agent` (agent tải chính sách, có ETag để trả 304 khi chưa đổi), `GET /commands/pending`, `GET /transparency` và `GET /audit/views` (dành cho Tray UI thật), `GET /children`, `GET /devices`, `GET /requests`, `GET /commands`. Web dùng `/sync/...` thay cho các API nhỏ lẻ này, vì một lần gọi lấy đủ mọi thứ giao diện cần.

---

## 6. Dữ liệu nằm ở đâu và sống bao lâu

### 6.1. Trên máy chủ (nguồn sự thật duy nhất)

Toàn bộ dữ liệu thật nằm trong **một file SQLite** (`ogk.db`). SQLite là cơ sở dữ liệu dạng file, không cần cài máy chủ riêng. Máy chủ bật chế độ **WAL** (ghi nhật ký trước): người đọc và người ghi không chặn nhau, hợp với tình huống agent đang ghi sự kiện trong lúc dashboard đọc báo cáo. Ngoài file chính còn hai file phụ `ogk.db-wal` và `ogk.db-shm`.

| Bảng | Chứa gì |
|---|---|
| `accounts` | Tài khoản phụ huynh: tên đăng nhập, số điện thoại, **bản băm** mật khẩu, email Google, số "epoch" của token |
| `otp_codes` | Mã OTP quên mật khẩu: **bản băm** của mã, hạn dùng, số lần nhập sai, đã dùng chưa |
| `children` | Trẻ: tên, năm sinh, thuộc tài khoản nào |
| `devices` | Thiết bị: tên, hệ điều hành, trạng thái, lần cuối báo về, **bản băm** token thiết bị, thời điểm hai bên đồng ý |
| `pairings` | Mã ghép nối 8 ký tự, hạn, trạng thái (đang chờ, đã nhập mã, trẻ đồng ý, trẻ từ chối) |
| `policies` | Chính sách của mỗi trẻ (quota, lịch, ứng dụng, tên miền) lưu dạng JSON, kèm số phiên bản và số phút cho thêm hôm nay |
| `usage_events` | Sự kiện sử dụng: chỉ có **tên ứng dụng hoặc tên miền**, số phút, thời điểm |
| `requests` | Yêu cầu của trẻ và quyết định của phụ huynh |
| `commands` | Lệnh xuống máy trẻ và trạng thái từng nấc |
| `audit` | Nhật ký "ai làm gì", gồm cả việc phụ huynh **xem** dữ liệu |
| `deletions` | Các lần "Xóa toàn bộ dữ liệu" |

**Dữ liệu tối thiểu.** Máy chủ chỉ lưu tên ứng dụng, tên miền và số phút. Không có chỗ nào để lưu nội dung trang web, tin nhắn, phím gõ, ảnh màn hình, camera hay micro. Cổng nhận sự kiện từ chối mọi trường lạ.

**Bí mật không lưu nguyên văn.** Mật khẩu và mã OTP lưu dạng bản băm scrypt; token thiết bị lưu bản băm SHA-256. Kể cả ai đọc được file cơ sở dữ liệu cũng không lấy được mật khẩu hay token.

**Vòng đời.** Sự kiện sử dụng tự xóa sau 90 ngày (tác vụ nền mỗi giờ). Phụ huynh bấm "Xóa toàn bộ dữ liệu" thì máy chủ xóa sự kiện và yêu cầu **ngay lập tức**, đồng thời gửi lệnh xóa xuống máy trẻ (máy ngoại tuyến thì lệnh nằm chờ). Quota, lịch, danh sách ứng dụng và nhật ký truy cập được giữ lại. Gỡ một thiết bị không làm mất dữ liệu của trẻ. Việc xóa và dọn đều được ghi vào nhật ký để trẻ thấy.

### 6.2. Trong trình duyệt

| Nơi | Khóa | Chứa gì | Sống bao lâu |
|---|---|---|---|
| Cookie (HttpOnly) | `ogk_session`, `ogk_csrf` | Phiên đăng nhập của phụ huynh và mã chống CSRF; `localStorage` `gio-xanh:token` chỉ còn dấu "cookie" | 12 giờ hoặc tới khi đăng xuất |
| `localStorage` | `gio-xanh:device` | Token thiết bị và mã thiết bị (nhận **một lần** lúc trẻ đồng ý) | Tới khi gỡ app hoặc quên máy |
| `localStorage` | `gio-xanh:child` | Trẻ đang được chọn ở dashboard (chỉ là lựa chọn giao diện) | Lâu dài |
| `localStorage` | `gio-xanh:v1` | **Chỉ ở chế độ bấm thử:** toàn bộ kho dữ liệu giả | Lâu dài |
| Bộ nhớ của trang (React state) | | Bản chụp trạng thái nhận từ máy chủ | Tới khi đóng hoặc tải lại tab |

Trình duyệt **không giữ dữ liệu sử dụng của trẻ lâu dài**: mỗi lần mở lại, web hỏi máy chủ lấy lại. Hai khóa token là hai khóa riêng nên cùng một trình duyệt có thể vừa là phụ huynh vừa giả lập máy trẻ khi trình bày.

### 6.3. Trên "máy trẻ"

Kiến trúc gốc có **kho dữ liệu cục bộ** (SQLite trong ProgramData) cho agent thật: giữ bản chính sách gần nhất để vẫn áp dụng khi mất mạng, và hàng đợi sự kiện chờ gửi. **Bản web không làm phần này** vì web không phải agent thật; agent Windows chưa được viết (xem mục 12).

### 6.4. Về thời gian

Trong cơ sở dữ liệu, mọi thời điểm lưu theo **UTC**. Chỉ khi cần biết "hôm nay là ngày nào", "đang là thứ mấy", "có đang trong giờ ngủ không" mới đổi sang múi giờ của gia đình. Việc này quan trọng: một sự kiện lúc 00:30 giờ Việt Nam thuộc về ngày mới, dù theo UTC vẫn là ngày hôm trước.

---

## 7. Kiến thức mạng máy tính được dùng ở đâu

### 7.1. Mô hình khách và chủ (client-server)

Máy chủ **chờ** ở một địa chỉ và cổng cố định (ở đây `127.0.0.1:8000`). Web (khách) chủ động gọi tới và nhận câu trả lời. Máy chủ **không tự gọi** tới trình duyệt (vì trình duyệt thường nằm sau NAT/tường lửa, không có địa chỉ cố định để gọi vào). Đây là lý do mọi thứ phải do bên web chủ động hỏi (hỏi định kỳ, heartbeat) hoặc giữ một kết nối mở sẵn (WebSocket).

### 7.2. HTTP request và response

Mỗi lần gọi gồm: dòng đầu (phương thức, đường dẫn), các **header** (ví dụ `Authorization`, `Content-Type`), và phần **thân** (JSON). Máy chủ trả lại: mã trạng thái, header, thân. Các header đáng chú ý trong hệ thống này:

- `Authorization`: mang token.
- `Content-Type`: cho biết thân là JSON.
- `Origin`: trình duyệt tự gắn, cho biết trang nào đang gọi (dùng cho CORS).
- `ETag` và `If-None-Match`: agent hỏi "chính sách của tôi còn mới không?"; chưa đổi thì máy chủ trả 304, không gửi lại cả bản chính sách.
- `Retry-After`: máy chủ báo "thử lại sau bao nhiêu giây" khi trả 429.

HTTP là giao thức **không lưu trạng thái** (stateless): máy chủ không nhớ bạn là ai giữa hai lần gọi. Vì vậy mỗi lần gọi đều phải mang token (xem mục 9).

### 7.3. REST và JSON

API được thiết kế theo kiểu **REST**: mỗi "thứ" (trẻ, thiết bị, yêu cầu, lệnh, chính sách) có một đường dẫn, và phương thức HTTP cho biết làm gì với nó. JSON là định dạng văn bản để biểu diễn dữ liệu. Máy chủ dùng khóa kiểu `camelCase` để khớp với web.

Hai kỹ thuật phụ trợ: **phân trang** (nhật ký chia trang, mỗi trang tối đa 100 dòng) để không bao giờ trả về danh sách quá dài; và **tính lũy đẳng cho sự kiện** (mục 8.4).

### 7.4. HTTPS và TLS

HTTP thường gửi mọi thứ dưới dạng chữ rõ: ai đứng giữa (cùng mạng Wi-Fi, nhà mạng) đọc được cả token. **TLS** giải quyết ba việc: **mã hóa** (người giữa không đọc được), **toàn vẹn** (không sửa được giữa đường), và **xác thực máy chủ** (chứng chỉ chứng minh "đây đúng là máy chủ bạn muốn nói chuyện").

Tóm tắt "bắt tay" TLS: trình duyệt chào kèm danh sách thuật toán hỗ trợ; máy chủ gửi chứng chỉ (có chữ ký của một tổ chức tin cậy); hai bên thỏa thuận ra một khóa phiên dùng chung (qua trao đổi khóa); từ đó mọi dữ liệu mã hóa bằng khóa phiên. Kiến trúc yêu cầu **TLS 1.2 trở lên**. Trên mạng LAN gia đình có thể dùng chứng chỉ tự ký (phải cài vào máy để tin cậy); trên VPS dùng chứng chỉ miễn phí của Let's Encrypt (Caddy lo tự động).

### 7.5. Chính sách cùng nguồn gốc và CORS

Trình duyệt có luật an toàn: trang tải từ một **nguồn gốc** (origin = giao thức + tên miền + cổng) không được tự do đọc phản hồi từ nguồn gốc khác. Ở đây web chạy ở `http://localhost:5173` còn API ở `http://127.0.0.1:8000`: khác tên miền và khác cổng, tức là **khác nguồn gốc**.

**CORS** là cơ chế để máy chủ nói "tôi cho phép nguồn gốc này gọi tôi". Khi web gọi kèm header `Authorization` hoặc gửi JSON, trình duyệt **hỏi trước** bằng một yêu cầu `OPTIONS` (gọi là "preflight"): "nguồn gốc X có được gọi phương thức Y với các header Z không?". Máy chủ trả lời qua các header `Access-Control-Allow-...`. Danh sách nguồn gốc được phép đặt ở biến `OGK_CORS_ORIGINS` (mặc định chỉ `http://localhost:5173`). Vì thế phải mở web bằng `localhost`, không phải `127.0.0.1`.

Máy chủ không dùng cookie nên đặt "không cho gửi thông tin đăng nhập kiểu cookie". Điều này còn kéo theo một lợi ích: không có tấn công CSRF (kẻ xấu lừa trình duyệt tự gửi cookie), vì token không tự động đi kèm yêu cầu.

### 7.6. Địa chỉ, cổng, LAN và VPS

Một dịch vụ mạng được xác định bởi **địa chỉ IP + cổng**. `127.0.0.1` (localhost) là "chính máy này", không ra khỏi máy. Cổng 5173 là web phát triển, 8000 là API, 443/8443 là HTTPS, 53 là DNS. Khi máy chủ đặt ở **LAN**, máy trẻ gọi tới địa chỉ nội bộ (ví dụ `192.168.1.x`). Khi đặt ở **VPS** (máy chủ thuê có địa chỉ công cộng), cần một tên miền trỏ tới nó (bản ghi DNS), mở cổng HTTPS ở tường lửa, và có chứng chỉ. Trong kiến trúc gốc, agent còn có **DNS Proxy ở `127.0.0.1:53`** để ghi nhận tên miền trẻ truy cập (phần này chưa làm).

### 7.7. Giới hạn tần suất (rate limit)

Bảo vệ máy chủ và tài khoản khỏi bị dội yêu cầu hoặc đoán mò:

| Giới hạn | Mức | Tính theo |
|---|---|---|
| Mọi yêu cầu | 300 mỗi phút | Địa chỉ IP |
| Đăng nhập sai | 5 lần trong 15 phút | Chuỗi định danh đang thử (tên đăng nhập hoặc số điện thoại) |
| Nhập mã ghép nối | 10 lần mỗi phút | Địa chỉ IP |
| Nhập sai mã OTP | 5 lần | Mỗi mã OTP |

Cách đếm là **cửa sổ trượt** (đếm số lần trong khoảng thời gian gần nhất). Bộ đếm nằm trong bộ nhớ của tiến trình, nên chỉ đúng khi chạy **một tiến trình** (đúng với máy chủ gia đình dùng SQLite).

### 7.8. Độ trễ, mất mạng và thử lại

Mạng có thể chậm hoặc đứt. Cách hệ thống ứng phó:

- Web phụ huynh mất mạng: hiện dòng "Mất kết nối với máy chủ, đang thử lại…", giữ dữ liệu cũ, tự thử lại mỗi 2,5 giây.
- Máy trẻ mất mạng: ngừng heartbeat. Sau 180 giây (cấu hình được) máy chủ coi máy là **ngoại tuyến**. Lệnh gửi tới lúc đó **nằm chờ trong cơ sở dữ liệu**, máy có mạng lại thì heartbeat đầu tiên mang lệnh tới.
- Gửi lại sự kiện sau khi mất mạng không bị đếm trùng (mục 8.4).

---

## 8. Socket, WebSocket, heartbeat và polling: dùng khi nào, dùng ra sao

### 8.1. Socket là gì

**Socket** là "ổ cắm" để hai chương trình nói chuyện qua mạng: một đầu là cặp (địa chỉ IP, cổng) của mình, đầu kia là cặp của đối phương. Phần lớn dùng **TCP**: giao thức đảm bảo dữ liệu tới đủ, đúng thứ tự, có "bắt tay ba bước" để mở kết nối. Quy trình cơ bản của socket TCP: máy chủ **lắng nghe** ở một cổng (listen) và **chấp nhận** kết nối (accept); máy khách **kết nối** tới (connect); cả hai gửi và nhận byte; xong thì đóng.

Bạn không phải viết socket thủ công: Uvicorn mở socket lắng nghe cổng 8000; trình duyệt mở socket TCP mỗi khi gọi `fetch`. HTTP chạy **trên** socket TCP. Hình dung: socket là đường dây điện thoại, HTTP là cách hai bên thưa gửi (xưng hô, hỏi, đáp) trên đường dây đó. DNS thì thường chạy trên **UDP** (gửi từng gói nhỏ, không bắt tay), đó là lý do DNS Proxy lắng nghe cổng 53 UDP.

### 8.2. Bốn cách "biết có thay đổi mới" và khi nào dùng cái nào

| Cách | Cách hoạt động | Ưu | Nhược | Dùng ở đâu trong hệ thống |
|---|---|---|---|---|
| **Hỏi định kỳ (polling)** | Khách cứ N giây gọi hỏi "có gì mới không" | Đơn giản, chạy mọi nơi, tự phục hồi khi mất mạng | Tốn yêu cầu; có độ trễ tối đa N giây | Web **đọc trạng thái** (`/sync/...` mỗi 2,5 giây) |
| **Heartbeat** | Agent định kỳ báo "tôi còn sống" và nhận luôn lệnh đang chờ | Vừa biết máy sống/chết, vừa là đường dự phòng đưa lệnh | Có độ trễ tối đa một chu kỳ (60 giây theo kiến trúc, 10 giây trong bản web) | Agent báo về máy chủ; máy chủ dựa vào đó để hiện **trực tuyến/ngoại tuyến** |
| **WebSocket** | Mở một kết nối giữ mở hai chiều; máy chủ đẩy tin bất cứ lúc nào | Gần như tức thì | Phải giữ kết nối, phải lo đứt và nối lại | **Lệnh gấp** từ máy chủ xuống máy trẻ |
| **Long polling / SSE** | Khách gọi và máy chủ "treo" câu trả lời tới khi có tin | | | **Không dùng** (chỉ nêu để so sánh) |

**Khi nào dùng cái nào:** việc nào cần **tức thì** và do máy chủ khởi xướng (có lệnh mới cho máy trẻ) thì dùng WebSocket. Việc nào chấp nhận trễ vài giây và cần **đơn giản, bền** (làm mới dashboard) thì dùng hỏi định kỳ. Việc nào vừa để biết máy sống vừa làm đường dự phòng thì dùng heartbeat. Dùng cả ba **bổ trợ nhau** chính là thiết kế của kiến trúc gốc.

### 8.3. WebSocket dùng ra sao ở đây (chuông báo, không phải đường chở hàng)

**Về giao thức.** WebSocket bắt đầu bằng một yêu cầu HTTP thường có header đề nghị "nâng cấp" (`Upgrade: websocket`). Máy chủ đồng ý bằng mã **101 Switching Protocols**. Từ đó, cùng một kết nối TCP đó chuyển sang giao thức khung tin của WebSocket: hai bên gửi tin cho nhau bất cứ lúc nào, không cần "hỏi một đáp một". Địa chỉ dùng `ws://` (hoặc `wss://` khi có TLS).

**Cách dùng ở đây:**

1. Máy trẻ (agent) mở kết nối tới `/ws/agent` kèm token thiết bị. Máy chủ kiểm tra token; **máy đã thu hồi hoặc đã gỡ bị đóng kết nối ngay** (mã đóng 4401). Mỗi thiết bị chỉ có tối đa **một** kết nối: kết nối mới thay kết nối cũ.
2. Khi phụ huynh làm gì đó cần xuống máy trẻ ngay (duyệt yêu cầu, cho thêm giờ, lưu chính sách), máy chủ tạo lệnh trong cơ sở dữ liệu rồi gửi qua WebSocket một tin rất ngắn: "có lệnh mới, mã là X, loại là Y". Máy chủ đợi khoảng 0,3 giây trước khi gửi, để giao dịch cơ sở dữ liệu kịp hoàn tất.
3. Nhận được "chuông", agent **gọi ngay một lần heartbeat** qua HTTP để lấy nội dung lệnh, rồi xác nhận từng nấc.
4. Cứ 30 giây agent gửi chữ "ping", máy chủ đáp "pong", để giữ kết nối khỏi bị thiết bị mạng trung gian cắt vì im lặng. Đứt thì agent tự nối lại sau 3 giây.

**Vì sao kênh này chỉ là chuông báo.** Có ba lý do thiết kế: (a) **an toàn**: nội dung lệnh và việc xác nhận vẫn đi qua HTTPS có kiểm tra quyền đầy đủ như mọi API khác; (b) **bền**: tin WebSocket có thể mất (đứt mạng đúng lúc), nhưng lệnh **vẫn nằm trong cơ sở dữ liệu** và heartbeat kế tiếp sẽ mang tới, nên không bao giờ mất lệnh; (c) **đơn giản**: kênh socket không cần biết nghiệp vụ.

**Một điểm cần biết.** API WebSocket của trình duyệt **không cho gắn header `Authorization`**, nên bản web phải đặt token trên địa chỉ (`?token=...`). Cách này có rủi ro token lọt vào file nhật ký truy cập của máy chủ web. Agent Python thật có thể dùng header, hoặc bản chạy thật nên dùng "vé" dùng một lần, sống ngắn. Đây là một giới hạn đã ghi ở mục 12.

### 8.4. Chống đếm trùng khi thử lại (tính lũy đẳng)

Agent gửi sự kiện sử dụng theo lô. Nếu mạng đứt giữa chừng, agent không biết lô đã tới hay chưa, nên **gửi lại**. Để không đếm hai lần, mỗi sự kiện mang một **mã do chính agent đặt**; máy chủ có ràng buộc duy nhất cho cặp (thiết bị, mã sự kiện), gặp mã đã có thì bỏ qua và đếm vào mục "trùng". Gửi một lô 5 lần cho kết quả giống hệt gửi 1 lần. Tính chất này gọi là **lũy đẳng** (idempotent).

Máy chủ còn từ chối: sự kiện có giờ ở tương lai quá 5 phút (đồng hồ máy trẻ chạy sai), sự kiện quá cũ so với hạn lưu, tên miền rỗng, và trường lạ.

### 8.5. Số liệu thời gian của bản web

| Việc | Chu kỳ |
|---|---|
| Web hỏi trạng thái (`/sync`) | 2,5 giây |
| Heartbeat của agent trong bản web | 10 giây (bản thật theo kiến trúc: 60 giây) |
| Ping giữ WebSocket | 30 giây |
| Nối lại WebSocket khi đứt | 3 giây |
| Khoảng cách giữa các nấc lệnh (đã nhận → đã áp dụng) | 0,6 giây, cố ý để người xem kịp thấy từng nấc |
| Máy chủ coi máy là ngoại tuyến | Sau 180 giây im lặng (cấu hình được) |

---

## 9. Đăng nhập, phiên làm việc và token

### 9.1. Đăng ký

1. Web kiểm tra dạng dữ liệu ngay trên trình duyệt: số điện thoại 10 số bắt đầu bằng 0; tên đăng nhập từ 3 ký tự, chỉ chữ không dấu, số, dấu chấm, gạch ngang, gạch dưới, có ít nhất một chữ cái; mật khẩu từ 10 ký tự; nhập lại phải khớp. Việc này chỉ để phản hồi nhanh.
2. Web gửi `POST /auth/register`. **Máy chủ kiểm tra lại toàn bộ** (không tin trình duyệt), rồi kiểm tra tên đăng nhập và số điện thoại chưa ai dùng. Trùng thì trả 409 kèm câu nói rõ ô nào trùng, web đưa lỗi vào đúng ô.
3. Máy chủ **băm mật khẩu** bằng **scrypt** (thuật toán băm cố ý chậm và tốn bộ nhớ để kẻ đoán mò khó thử hàng loạt), kèm một chuỗi "muối" ngẫu nhiên 16 byte riêng cho mỗi tài khoản. Chỉ lưu bản băm; mật khẩu gốc không lưu.
4. Máy chủ tạo tài khoản và trả về **token đăng nhập**. Web lưu token, rồi chuyển sang bước Thêm thiết bị.

### 9.2. Đăng nhập

1. Người dùng nhập số điện thoại, tên đăng nhập hoặc email Google, và mật khẩu. Web gửi `POST /auth/login`.
2. Máy chủ tìm tài khoản theo một trong ba cách đó, băm mật khẩu vừa nhập và so với bản băm đã lưu bằng phép so sánh **thời gian không đổi** (để kẻ xấu không đo thời gian phản hồi mà đoán được số ký tự đúng). Nếu không có tài khoản, máy chủ **vẫn băm một lần giả** cho tốn thời gian tương đương, nên không ai phân biệt được "không có tài khoản" với "sai mật khẩu" qua độ trễ.
3. Sai: trả **một câu duy nhất** "Thông tin đăng nhập không đúng", dù không có tài khoản hay sai mật khẩu (không lộ ai có tài khoản). Mỗi lần sai được đếm; đủ 5 lần sai trong 15 phút cho cùng một chuỗi định danh (tên đăng nhập hoặc số điện thoại, đúng như người dùng gõ) thì khóa tạm (429).
4. Đúng: máy chủ tạo token và trả về.

### 9.3. Token của phụ huynh (JWT)

Token đăng nhập là một **JWT** (JSON Web Token) ký bằng **HS256** (thuật toán ký dùng khóa bí mật chung của máy chủ). Một JWT gồm ba phần nối bằng dấu chấm: phần đầu (thuật toán), phần nội dung (mã tài khoản, số "epoch", giờ cấp, giờ hết hạn) và phần chữ ký. **Máy chủ không cần lưu token**: mỗi lần nhận, nó tính lại chữ ký bằng khóa bí mật; khớp thì nội dung đáng tin. Đó là lý do gọi là **không lưu trạng thái** (stateless) và dễ mở rộng.

- **Hạn dùng:** 12 giờ (cấu hình được). Hết hạn thì trả 401, web đưa người dùng về trang Đăng nhập kèm thông báo.
- **Số epoch:** mỗi tài khoản có một số đếm, tăng lên mỗi khi đổi mật khẩu. Token mang theo số epoch lúc cấp; số không còn khớp thì token **mất hiệu lực ngay**. Nhờ vậy đổi mật khẩu là đăng xuất mọi phiên cũ ở mọi thiết bị, mà không cần danh sách đen.
- Token chỉ là **thẻ ra vào**: cầm token là vào được, nên phải giữ bí mật và chỉ truyền qua HTTPS.

### 9.4. Lưu token ở trình duyệt và đăng xuất

- **Từ 22/11/2026 (đề F5.2):** máy chủ đặt cookie phiên `ogk_session` **HttpOnly** (JavaScript không đọc được, nên mã độc chèn vào trang không lấy được phiên), SameSite=Lax, Secure khi chạy thật; web gọi API cùng nguồn qua proxy `/api` để cookie đi kèm, và gửi header `X-CSRF-Token` (lấy từ cookie `ogk_csrf`) cho mọi thao tác ghi. Trình duyệt chỉ nhớ dấu "đang đăng nhập bằng cookie", không giữ token.
- **Đăng xuất:** web gọi `POST /auth/logout`, máy chủ xóa phiên khỏi cơ sở dữ liệu và xóa cookie: mã phiên cũ, kể cả bản đã bị chép, không dùng được nữa.
- **Nhiều tab:** tab nào đăng nhập hoặc đăng xuất thì các tab khác nhận biết nhờ sự kiện `storage` của trình duyệt và tự theo.
- **Trước khi vào trang phụ huynh,** web chờ lần tải trạng thái đầu tiên xong, nên không bị nháy ra trang Đăng nhập khi tải lại trang.

### 9.5. Đăng nhập bằng Google

Hiện là **giả lập**: cửa sổ "chọn tài khoản" do web vẽ, máy chủ **tin email** web gửi lên. Bản thật phải dùng **OAuth 2.0 / OpenID Connect**: trình duyệt chuyển sang trang của Google, người dùng tự đăng nhập ở đó (ứng dụng **không bao giờ thấy mật khẩu Gmail**), Google trả về một **id_token** có chữ ký của Google; máy chủ phải **kiểm tra chữ ký, người nhận (audience) và hạn** của id_token rồi mới tin email. Chưa làm bước kiểm tra này nên tính năng chỉ dùng để thử.

Với Google, quy tắc là: nếu email đã có tài khoản thì đăng nhập; nếu chưa có thì web hỏi "Tạo tài khoản bằng Google này?" và chỉ tạo khi người dùng xác nhận. Tài khoản tạo bằng Google **không có mật khẩu riêng**, nên không đăng nhập bằng mật khẩu và không dùng được "quên mật khẩu".

### 9.6. Token của thiết bị (máy trẻ)

Đây là một loại chìa khóa khác, cho agent:

- Là một chuỗi ngẫu nhiên dài bắt đầu bằng `ogk_`, sinh từ bộ sinh số ngẫu nhiên an toàn mật mã.
- Máy chủ **chỉ lưu bản băm SHA-256**. Token thật chỉ được trả về **đúng một lần**, ngay lúc trẻ bấm đồng ý, và máy trẻ phải lưu lại ngay.
- Chỉ cấp khi **trẻ tự đồng ý**: không có sự đồng ý của trẻ thì không có token, nên máy không gửi được gì.
- Máy chủ phân biệt hai loại token: token `ogk_` gọi API của phụ huynh thì bị từ chối, và ngược lại.
- **Thu hồi:** thiết bị đã thu hồi hoặc đã gỡ thì mọi API ghi của nó trả 403 ngay lập tức (gửi sự kiện, heartbeat, gửi yêu cầu, giữ WebSocket). Máy ngừng ghi ngay, đúng Quy định 4. Riêng việc **đọc lại trạng thái của chính mình** (`/sync/device`) vẫn được, để màn hình hiện đúng chữ "Đã thu hồi đồng thuận".

### 9.7. Tóm tắt các loại "chìa khóa"

| Chìa khóa | Ai giữ | Sinh ra khi nào | Hạn | Máy chủ lưu gì |
|---|---|---|---|---|
| Mật khẩu | Phụ huynh | Đăng ký | Tới khi đổi | Bản băm scrypt |
| Token đăng nhập (JWT) | Phụ huynh | Đăng nhập, đăng ký | 12 giờ | Không lưu (chỉ lưu số epoch của tài khoản) |
| Mã OTP | Phụ huynh | Quên mật khẩu | 5 phút, 5 lần thử | Bản băm scrypt |
| Reset token (JWT) | Phụ huynh | Nhập đúng OTP | 10 phút, dùng một lần | Không lưu |
| Mã ghép nối 8 ký tự | Phụ huynh đọc cho trẻ | Thêm thiết bị | 10 phút | Nguyên văn (cần cho phụ huynh xem lại, sống ngắn) |
| Claim token | Máy trẻ | Nhập đúng mã ghép nối | Trong hạn mã ghép nối | Bản băm SHA-256 |
| Token thiết bị | Máy trẻ | Trẻ đồng ý | Tới khi thu hồi hoặc gỡ | Bản băm SHA-256 |

---

## 10. Quên mật khẩu: SMS và mã OTP

### 10.1. OTP là gì

**OTP** (One-Time Password: mật khẩu dùng một lần) là một mã ngắn, ở đây là **6 chữ số**, chỉ có tác dụng trong thời gian ngắn và chỉ dùng được một lần. Mục đích: chứng minh "người đang đặt lại mật khẩu đang cầm số điện thoại đã đăng ký". Biết mật khẩu cũ thì không cần OTP; **quên** mật khẩu thì cách duy nhất là chứng minh sở hữu số điện thoại.

### 10.2. Luồng đầy đủ ba bước

**Bước 1: yêu cầu mã** (màn "Quên mật khẩu").

1. Người dùng nhập số điện thoại hoặc tên đăng nhập. Web gửi `POST /auth/password/forgot`.
2. Máy chủ tìm tài khoản. **Luôn trả cùng một thông điệp** ("Nếu thông tin khớp một tài khoản, mã xác minh đã được gửi tới số điện thoại đã đăng ký"), dù có tài khoản hay không. Nhờ vậy người ngoài không dò được ai có tài khoản. Tài khoản tạo bằng Google (không có mật khẩu) cũng nhận thông điệp y hệt nhưng không có gì được gửi.
3. Nếu có tài khoản, máy chủ **sinh mã 6 chữ số** bằng bộ sinh số ngẫu nhiên an toàn mật mã (không dùng bộ sinh số ngẫu nhiên thường, vì thứ đó đoán trước được).
4. Máy chủ lưu **bản băm scrypt** của mã (không lưu mã gốc), kèm: **hạn 5 phút**, bộ đếm nhập sai bằng 0, cờ "đã dùng" bằng sai. Dù ai đọc được cơ sở dữ liệu cũng không biết mã là gì.
5. Máy chủ **gửi mã tới số điện thoại** của tài khoản qua SMS (xem 10.3). **Hiện chưa nối cổng SMS.**

**Bước 2: nhập mã** (màn "Nhập mã xác minh").

1. Người dùng nhập 6 số. Ô nhập mã tự nhảy sang ô kế, dán được cả dãy, và nhận được cả mã tự điền từ tin nhắn.
2. Web gửi `POST /auth/password/verify` kèm định danh và mã.
3. Máy chủ lấy mã OTP mới nhất chưa dùng của tài khoản và kiểm tra: còn hạn không, đã sai quá 5 lần chưa. Rồi băm mã vừa nhập và so với bản băm đã lưu.
4. **Sai:** tăng bộ đếm sai (và **lưu bộ đếm này dù yêu cầu trả lỗi**, nếu không kẻ xấu cứ thế thử mãi), trả một câu chung "Mã xác minh không đúng hoặc đã hết hạn". Đủ 5 lần sai thì mã bị khóa: nhập đúng cũng không nhận. Muốn thử tiếp phải xin mã mới.
5. **Đúng:** đánh dấu mã đã dùng (không dùng lại được), và trả về một **reset token**: một JWT ký bằng khóa bí mật, có mục đích ghi rõ là "đặt lại mật khẩu", sống **10 phút**.

**Bước 3: đặt mật khẩu mới** (màn "Đặt mật khẩu mới").

1. Web gửi `POST /auth/password/reset` kèm reset token và mật khẩu mới (từ 10 ký tự).
2. Máy chủ kiểm tra reset token: chữ ký đúng, mục đích đúng là "reset", còn hạn, số epoch còn khớp.
3. Máy chủ **băm mật khẩu mới**, lưu vào, và **tăng số epoch** của tài khoản. Hai hệ quả: mọi phiên đăng nhập cũ bị đăng xuất, và chính reset token này không dùng lại được (vì epoch đã đổi).
4. Web đưa người dùng về trang Đăng nhập kèm thông báo "Đã đổi mật khẩu".

**Gửi lại mã.** Ở bước 2 có nút "Gửi lại mã", mở sau **45 giây** đếm ngược (đồng hồ thật của trình duyệt). Bấm thì web gọi lại bước 1: máy chủ sinh mã mới; mã cũ không còn là mã mới nhất nên không dùng được.

### 10.3. SMS gửi như thế nào (thiết kế cho bản chạy thật)

**Máy chủ không tự gửi được SMS.** SMS đi qua mạng viễn thông của nhà mạng, nên máy chủ phải nhờ một bên có kết nối tới nhà mạng. Có ba cách phổ biến:

1. **Cổng SMS qua API (phổ biến nhất).** Đăng ký với một nhà cung cấp dịch vụ SMS (trong nước có các đơn vị cung cấp SMS Brandname và SMS OTP; quốc tế có Twilio, Vonage...). Họ cấp một khóa API. Máy chủ gửi một **yêu cầu HTTPS** tới API của họ, nội dung gồm: số điện thoại người nhận, nội dung tin (ví dụ "Mã xác minh Giờ Xanh của bạn là 482910, có hiệu lực 5 phút. Không chia sẻ mã này cho ai."), và khóa API. Nhà cung cấp chuyển tin tới trung tâm tin nhắn của nhà mạng (SMSC), nhà mạng phát tới điện thoại. Nhà cung cấp trả về mã trạng thái gửi, và thường có thể gọi ngược về máy chủ để báo "đã tới máy" hoặc "thất bại" (gọi là webhook báo cáo giao nhận).
2. **Kết nối giao thức SMPP** trực tiếp tới nhà mạng hoặc nhà cung cấp: dành cho lượng tin rất lớn, phức tạp hơn nhiều.
3. **Modem GSM** cắm vào máy chủ với SIM thật, gửi bằng lệnh điều khiển modem: chỉ hợp quy mô nhỏ hoặc thử nghiệm.

Với dự án này, chỗ cần làm là một hàm "gửi SMS" duy nhất được gọi ở bước 1, bên trong gọi API của nhà cung cấp đã chọn. Phần còn lại của luồng (sinh mã, băm, hạn, đếm sai, reset token) **đã có và đã được kiểm thử**.

**Những điều phải để ý khi chạy thật:**

- **Chi phí và lạm dụng.** Mỗi SMS tốn tiền. Kẻ xấu có thể bấm "Quên mật khẩu" hàng loạt để làm cạn tiền hoặc làm phiền người khác (gọi là "SMS pumping"). Vì vậy cần giới hạn số lần xin mã theo số điện thoại và theo địa chỉ IP, và có thể thêm bước chứng minh người thật (CAPTCHA). Hiện giới hạn chung theo IP đã có; giới hạn riêng cho việc xin mã là việc nên bổ sung.
- **Quy định về tên người gửi.** SMS gửi dưới tên thương hiệu thường phải đăng ký trước với nhà mạng.
- **Độ tin cậy.** SMS không bảo đảm tới nơi và tới đúng lúc. Vì vậy mới có hạn 5 phút, nút "Gửi lại mã", và thông điệp "nếu khớp thì đã gửi" thay vì khẳng định.
- **Nội dung tin.** Nên có tên ứng dụng, thời hạn, và lời dặn không chia sẻ mã.
- **Rủi ro SIM bị đánh cắp.** SMS là cách xác minh chấp nhận được cho ứng dụng gia đình, nhưng không mạnh bằng ứng dụng xác thực (TOTP) hay khóa bảo mật.

### 10.4. Chế độ phát triển (đang dùng hiện nay)

Vì chưa nối cổng SMS, máy chủ có **chế độ phát triển** (biến `OGK_DEV_MODE`): khi bật, phản hồi của bước 1 kèm thêm mã ở trường `devCode`, và web hiện dòng "Chế độ phát triển: mã của bạn là ......" ở bước 2 để người thử không phải chờ tin nhắn. **Khi tắt chế độ này (mặc định), phản hồi không bao giờ chứa mã**, đúng như bản chạy thật.

Ở chế độ bấm thử (không máy chủ), không có OTP thật: mã 6 số nào cũng được chấp nhận ở bước 2, và việc đặt mật khẩu mới chỉ sửa dữ liệu giả trong trình duyệt.

### 10.5. Vì sao thiết kế như vậy (bảng tóm tắt)

| Quyết định | Lý do |
|---|---|
| Mã 6 chữ số, sinh bằng bộ sinh số an toàn | Đủ ngắn để gõ, đủ khó đoán khi kèm giới hạn thử |
| Lưu bản băm, không lưu mã | Lộ cơ sở dữ liệu cũng không lộ mã |
| Hạn 5 phút | Mã bị lộ cũng nhanh hết tác dụng |
| Khóa sau 5 lần sai | Chống đoán 1.000.000 khả năng |
| Lưu số lần sai dù lỗi | Không có đường tránh bộ đếm |
| Thông điệp luôn giống nhau | Không lộ ai có tài khoản |
| Tách "OTP" và "reset token" | OTP chỉ chứng minh sở hữu điện thoại; reset token mới cho quyền đổi mật khẩu, có hạn riêng, dùng một lần |
| Đổi mật khẩu thì tăng epoch | Đăng xuất mọi phiên cũ, vô hiệu reset token |

---

## 11. Ghép nối thiết bị, đồng thuận và lệnh xuống máy trẻ

### 11.1. Ghép nối (cả hai bên cùng đồng ý, Quy định 4)

1. **Phụ huynh nhập thông tin** trẻ và tên máy, rồi đọc màn "Đồng thuận" nêu rõ app thu thập gì và KHÔNG thu thập gì. Phải tích "Tôi đã đọc và đồng ý" mới bấm được nút tạo mã. Web gửi `POST /enroll/start` kèm cờ xác nhận này; thiếu cờ thì máy chủ từ chối (422).
2. Máy chủ tạo trẻ (nếu là trẻ mới), tạo thiết bị ở trạng thái "chờ ghép nối" (đã ghi thời điểm phụ huynh đồng ý), tạo **mã 6 số** sống 10 phút, và ghi nhật ký "Đồng ý ghép nối".
3. Phụ huynh đọc mã cho trẻ. Màn hình phụ huynh hiện ba dòng trạng thái: phụ huynh đã đồng ý, máy của trẻ nhập mã, trẻ đã đồng ý. Dòng đổi **tự động** nhờ polling `/sync/parent`, không cần tải lại.
4. **Trẻ nhập mã** trên máy: `POST /enroll/claim`. Máy chủ giới hạn 10 lần thử mỗi phút mỗi IP, kiểm tra mã còn hạn (hết hạn trả 410). Đúng thì trả: tên máy, tên trẻ, danh sách "bố mẹ sẽ thấy" và "bố mẹ sẽ KHÔNG thấy", và một **claim token** dùng một lần. Trạng thái chuyển sang "đã nhập mã".
5. **Trẻ đọc rồi quyết định:** `POST /enroll/consent` kèm claim token và lựa chọn.
   - **Không đồng ý:** trạng thái "trẻ từ chối", ghi nhật ký, **không có token nào được cấp**, app không kích hoạt.
   - **Đồng ý:** máy chủ sinh token thiết bị, lưu bản băm, đặt thiết bị "trực tuyến", ghi thời điểm trẻ đồng ý, và **trả token đúng một lần**. Máy trẻ lưu token rồi bắt đầu làm việc.

Các nhãn nội dung "thu thập" và "không thu thập" ở bước 4 do **máy chủ** trả về, nên máy trẻ hiển thị đúng những gì máy chủ công bố.

### 11.2. Lệnh xuống máy trẻ

Mỗi lệnh đi qua các **nấc**: **Đã gửi** (máy chủ đã tạo) → **Máy trẻ đã nhận** → **Đã áp dụng**. Có thể **thất bại** hoặc **bị hủy**.

1. Phụ huynh làm một việc cần xuống máy trẻ. Các loại lệnh: cộng giờ, mở ứng dụng, mở trang web, xóa dữ liệu, chính sách mới, thu hồi.
2. Máy chủ tạo lệnh ở nấc "Đã gửi" và gửi "chuông" qua WebSocket nếu máy đang giữ kết nối.
3. Agent nhận chuông (hoặc đến chu kỳ heartbeat kế tiếp), nhận danh sách lệnh đang chờ trong phản hồi heartbeat, rồi xác nhận **"đã nhận"**, chờ một nhịp ngắn, rồi xác nhận **"đã áp dụng"** (`POST /commands/{mã}/ack`).
4. Máy chủ **không cho nhảy lùi hoặc làm lại** lệnh đã xong: chỉ cho "đã gửi → đã nhận → đã áp dụng" (hoặc thất bại).
5. Khi lệnh ở nấc "đã áp dụng", máy chủ thực hiện **tác động của lệnh**: lệnh cộng giờ thì tăng số phút cho thêm của hôm nay; lệnh mở trang web thì bỏ tên miền khỏi danh sách chặn (hoặc thêm vào danh sách cho phép); lệnh xóa dữ liệu và chính sách mới thì ghi nhật ký.
6. **Hủy** chỉ được khi máy chưa nhận (còn ở nấc "Đã gửi"). **Gửi lại** chỉ được với lệnh đã thất bại và máy còn được quản lý.
7. Máy ngoại tuyến thì lệnh **nằm chờ** trong cơ sở dữ liệu; máy có mạng lại, heartbeat đầu tiên mang tới.
8. Thu hồi hoặc gỡ một máy thì mọi lệnh đang đi của máy đó bị **hủy ngay**, và mọi yêu cầu đang chờ của máy đó cũng bị đóng.

Trong phần trình bày, từ lúc phụ huynh bấm "Duyệt" tới khi lệnh "đã áp dụng" là khoảng **một giây** khi WebSocket đang nối, và tối đa một chu kỳ heartbeat khi không có WebSocket.

### 11.3. Yêu cầu của trẻ

- **Xin thêm giờ:** số phút và lý do; mỗi lúc chỉ được một yêu cầu xin giờ đang chờ.
- **Xin mở ứng dụng:** chọn ứng dụng trong danh sách và số phút.
- **Xin mở trang web:** tên miền (được chuẩn hóa: "https://Game.Example:8080/abc" thành "game.example").
- **Thu hồi đồng thuận:** phụ huynh **chỉ có thể xác nhận**. Máy chủ **không có đường nào để từ chối** yêu cầu này (thử duyệt hoặc từ chối trả 409). Xác nhận thì máy ngừng ghi ngay.
- Trẻ có thể **hủy** yêu cầu đang chờ. Yêu cầu trùng bị từ chối (409) kèm câu giải thích.

### 11.4. Minh bạch và nhật ký

- **Cùng một nguồn dữ liệu.** Dashboard phụ huynh và Màn hình minh bạch của trẻ lấy dữ liệu từ **cùng một hàm dựng báo cáo** ở máy chủ, và từ cùng một hàm dựng trạng thái (`/sync`). Trẻ không thể thấy khác phụ huynh.
- **Phụ huynh xem là để lại dấu vết.** Mở Báo cáo hoặc Nhật ký là một lần "xem", máy chủ ghi một dòng nhật ký **trước khi** trả dữ liệu. Cùng một lượt xem lặp lại trong 60 giây chỉ ghi một lần (tải lại trang không làm đầy nhật ký). Những dòng này hiện trong Màn hình minh bạch của trẻ. Đổi quota, đổi tên trẻ, xóa dữ liệu... cũng được ghi.
- **Nhật ký có phân trang** và lọc theo người làm (phụ huynh, trẻ, hệ thống).

---

## 12. Những gì chưa làm hoặc đang làm giả

Ghi rõ để không ai hiểu nhầm:

| Mục | Tình trạng |
|---|---|
| **OGK-Agent thật** (dịch vụ Windows, Tray UI, DNS Proxy 127.0.0.1:53, thực thi chặn) | **Mới xong lát 1 và 2 trong 5** (thư mục `agent/`): ghép nối có đồng ý của trẻ, heartbeat, tải chính sách, đếm giờ bằng cảm biến Windows thật, sổ tay SQLite, nhận lệnh qua WebSocket, ngừng ghi khi bị thu hồi. Lát 2 thêm biểu tượng ở khay hệ thống cho trẻ (đồng hồ, xin thêm giờ, Màn hình minh bạch, thu hồi đồng thuận, gỡ). Chạy bằng dòng lệnh và **chưa chặn thật** (chỉ ghi nhật ký và báo cho trẻ). Còn: chặn thật, Windows Service, DNS Proxy. Chi tiết ở `agent/README.md`. Tab máy trẻ trên web vẫn chỉ *mô phỏng* agent |
| Gửi SMS OTP | **Chưa nối cổng SMS.** Có chế độ phát triển trả mã trong phản hồi. Phần còn lại của luồng OTP đã làm và kiểm thử |
| Đăng nhập Google | **Giả lập.** Máy chủ tin email gửi lên, chưa kiểm tra `id_token` do Google ký |
| Phiên phụ huynh | **Đã làm 22/11/2026:** cookie HttpOnly, chống CSRF, đăng xuất hủy phiên phía máy chủ |
| Token WebSocket đặt trên địa chỉ | Do trình duyệt không cho gắn header; chạy thật nên dùng vé ngắn hạn dùng một lần |
| Giới hạn tần suất nằm trong bộ nhớ | Chỉ đúng khi chạy một tiến trình. Chạy nhiều tiến trình phải chuyển bộ đếm sang nơi dùng chung |
| Giới hạn xin mã OTP theo số điện thoại | Mới có giới hạn chung theo IP; nên bổ sung giới hạn riêng khi nối SMS thật |
| Cập nhật dashboard bằng hỏi định kỳ 2,5 giây | Đơn giản và bền; có thể đổi sang đẩy từ máy chủ (SSE hoặc WebSocket) nếu cần tức thì hơn |
| Heartbeat 10 giây trong bản web | Bản thật theo kiến trúc là 60 giây |
| Di chuyển cơ sở dữ liệu (migration) | Alembic (từ 27/11/2026): `ogk_server/migrations/`, máy chủ tự nâng cấp lúc khởi động; cơ sở dữ liệu có từ trước được vá và đánh dấu một lần (`legacy.py`) |
| Khóa bí mật mặc định | Chỉ để chạy thử. **Bắt buộc đặt `OGK_SECRET_KEY` riêng khi chạy thật** |
| HTTPS | Máy chủ hỗ trợ (cờ TLS hoặc reverse proxy) nhưng phải tự bật và tự có chứng chỉ |
| Giao diện điện thoại | **Đã làm 22/11/2026:** dashboard co giãn từ 390 px, menu thành ngăn kéo dưới 768 px. Màn "máy của trẻ" giả lập vẫn là màn hình máy tính (vì agent chạy trên Windows) |
| Công cụ demo "nhảy giờ" | Chỉ có ở chế độ bấm thử (đồng hồ giả). Với máy chủ thật, thời gian là thời gian thật |

---

## 13. Phụ lục: bảng tra nhanh

### 13.1. Danh sách API của máy chủ

| Nhóm | Endpoint | Ai gọi |
|---|---|---|
| Tài khoản | `POST /auth/register`, `/auth/login`, `/auth/google`, `/auth/password/forgot`, `/auth/password/verify`, `/auth/password/reset`; `GET /auth/me` | Phụ huynh (chưa cần token, trừ `me`) |
| Trẻ và thiết bị | `GET, POST /children`, `PATCH /children/{mã}`, `DELETE /children/{mã}/data`, `GET /devices`, `POST /devices/{mã}/revoke`, `DELETE /devices/{mã}` | Phụ huynh |
| Ghép nối | `POST /enroll/start`, `GET /enroll/{mã}`, `POST /enroll/{mã}/regenerate`, `DELETE /enroll/{mã}`; `POST /enroll/claim`, `POST /enroll/consent` | Phụ huynh; máy trẻ (hai cái sau) |
| Chính sách | `GET, PUT /policy/{mã trẻ}`, `POST /policy/{mã trẻ}/bonus`; `GET /policy/agent` | Phụ huynh; agent |
| Sự kiện | `POST /events`, `POST /events/heartbeat` | Máy trẻ |
| Lệnh | `GET /commands/pending`, `POST /commands/{mã}/ack`; `GET /commands`, `POST /commands/{mã}/cancel`, `POST /commands/{mã}/retry` | Máy trẻ; phụ huynh |
| Yêu cầu | `POST /requests`, `GET /requests/mine`, `POST /requests/{mã}/cancel`; `GET /requests`, `POST /requests/{mã}/approve`, `/reject`, `/confirm-revoke` | Máy trẻ; phụ huynh |
| Báo cáo | `GET /reports/{mã trẻ}`, `GET /transparency` | Phụ huynh; máy trẻ |
| Nhật ký | `GET /audit`, `GET /audit/views` | Phụ huynh; máy trẻ |
| Đồng bộ cho web | `GET /sync/parent`, `GET /sync/device`, `POST /devices/self/uninstall` | Phụ huynh; máy trẻ |
| WebSocket | `/ws/agent` | Máy trẻ |
| Kiểm tra sống | `GET /healthz` | Ai cũng được |

### 13.2. Các trạng thái của thiết bị

| Trạng thái | Nghĩa |
|---|---|
| Chờ ghép nối | Đã tạo mã, trẻ chưa đồng ý. Chưa có token |
| Trực tuyến | App đang chạy và báo về gần đây |
| Ngoại tuyến | App cài nhưng quá lâu không báo về (mất mạng). Lệnh nằm chờ |
| Đã gỡ app | Trẻ tự gỡ. Máy ngừng ghi |
| Đã thu hồi đồng thuận | Phụ huynh hoặc trẻ (qua yêu cầu) thu hồi. Máy ngừng ghi |

### 13.3. Thuật ngữ

| Từ | Nghĩa ngắn |
|---|---|
| API | Tập các "cửa" mà một chương trình mở ra để chương trình khác gọi vào |
| REST | Cách thiết kế API: mỗi thứ một đường dẫn, phương thức HTTP cho biết làm gì |
| JSON | Định dạng văn bản để biểu diễn dữ liệu có cấu trúc |
| Token | Chuỗi dùng như thẻ ra vào, đính kèm mỗi lần gọi |
| JWT | Loại token tự chứa thông tin và có chữ ký |
| Băm (hash) | Biến một chuỗi thành một "dấu vân tay" không đảo ngược được |
| Muối (salt) | Chuỗi ngẫu nhiên trộn vào trước khi băm để hai mật khẩu giống nhau cho hai bản băm khác nhau |
| TLS / HTTPS | Mã hóa và xác thực đường truyền |
| CORS | Cơ chế để máy chủ cho phép trang web ở nguồn gốc khác gọi mình |
| Polling | Hỏi lặp đi lặp lại theo chu kỳ |
| Heartbeat | Tín hiệu "tôi còn sống" gửi định kỳ |
| WebSocket | Kết nối hai chiều giữ mở, cho phép máy chủ đẩy tin |
| Socket | Ổ cắm mạng: một đầu của kết nối, xác định bởi địa chỉ IP và cổng |
| Lũy đẳng | Làm một việc nhiều lần cho kết quả như làm một lần |
| Rate limit | Giới hạn số lần gọi trong một khoảng thời gian |
| WAL | Chế độ ghi nhật ký trước của SQLite, cho đọc và ghi không chặn nhau |
| OTP | Mật khẩu dùng một lần |
| SMS gateway | Dịch vụ trung gian giúp máy chủ gửi tin nhắn SMS qua nhà mạng |
