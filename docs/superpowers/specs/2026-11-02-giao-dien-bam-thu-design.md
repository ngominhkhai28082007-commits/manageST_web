# Thiết kế: Giao diện bấm thử (UI/UX) — phụ huynh và máy của trẻ

Ngày: 02/11/2026 · Nhánh: `feature/giao-dien-bam-thu`

Ký hiệu: **[Người dùng]** = người dùng đã quyết · **[AI]** = AI tự chọn (người dùng giao) · **[Đoán]** = AI đoán, người dùng đã xác nhận "đúng"

---

## 1. Mục đích

Biến bộ wireframe xám trong `wireframe/` thành một **web chạy trên localhost, bấm được mọi nút**,
với **dữ liệu mẫu**, có màu sắc và độ hoàn thiện thật. **[Người dùng]**

Dùng để trình bày ý tưởng và làm nền giao diện. Việc nối vào máy chủ thật (OGK-Server) để sang
giai đoạn backend. **[Người dùng]**

## 2. Mục tiêu / Không làm / Tuyệt đối tránh

**Mục tiêu**
- Làm cả hai bên: dashboard phụ huynh **và** các màn của trẻ (giả lập trên trình duyệt). **[Người dùng]**
- Đủ các màn trong `wireframe/` (danh sách ở mục 6), giữ bố cục wireframe, thay màu và hoàn thiện chi tiết. **[Đoán]**
- Hai bên dùng **chung một kho dữ liệu mẫu**: phụ huynh bấm Duyệt thì đồng hồ của trẻ cộng giờ ngay, và ngược lại. **[AI]**
- Tải lại trang không mất dữ liệu. Có nút **"Đặt lại dữ liệu mẫu"**. **[Đoán]**

**Không làm**
- Không có máy chủ, không có cơ sở dữ liệu thật, không đăng nhập thật.
- Không làm bản điện thoại. Chỉ màn máy tính, rộng từ 1280px (quyết định ngày 23/10). **[Người dùng]**
- Không làm app Windows thật cho trẻ. Khay hệ thống và cửa sổ chỉ là giả lập trên web.

**Tuyệt đối tránh** (vi phạm thì coi như hỏng dù vẫn chạy)
- Làm sai Quy định 4. Màn hình minh bạch của trẻ phải đọc **đúng cùng dữ liệu** mà dashboard phụ huynh đọc.
  Không màn nào của phụ huynh được hiện dữ liệu mà trẻ không xem được.
- Rải điều khoản và quyền riêng tư khắp các màn. Những nội dung đó gom về màn Chính sách
  (memory `feedback-policy-screen`). Riêng màn đồng thuận lúc ghép nối vẫn giữ bản tóm tắt.
- Glassmorphism, gradient tím, hiệu ứng phát sáng (Quy định 2).

## 3. Công nghệ

| Phần | Chọn | Vì sao |
|---|---|---|
| Khung | **React + Vite + TypeScript** (mẫu `react-ts` của Vite) **[Người dùng chọn TypeScript]** | Có khoảng 40 màn với nhiều mảnh lặp lại. TypeScript bắt lỗi sai kiểu dữ liệu ngay lúc viết, và các kiểu dữ liệu về sau dùng làm "hợp đồng" với backend |
| CSS | **Tailwind CSS v4** (plugin `@tailwindcss/vite`), khai báo màu, font, bo góc trong `@theme` ở `src/index.css` **[Người dùng]** | Viết style ngay trong JSX, tên class như `bg-primary` lấy thẳng từ bảng màu F |
| Chuyển trang | `react-router-dom` **[AI]** | Mỗi màn có một đường dẫn riêng, bấm Back của trình duyệt vẫn chạy |
| Biểu tượng | `lucide-react` (SVG) | Bộ icon thống nhất, không dùng emoji |
| Biểu đồ | Tự vẽ bằng SVG/CSS (cột 7 ngày, vòng tròn quota, thanh xếp chồng) | Chỉ có 3 kiểu biểu đồ đơn giản, không cần thư viện |
| Kiểm thử | `vitest`, chỉ cho phần xử lý dữ liệu (reducer) | Đây là phần lõi mà backend sẽ làm lại, nên cần chắc đúng |

Thư mục: toàn bộ code nằm trong **`web/`** ở gốc repo.

## 4. Hình thức

### 4.1 Màu — bảng F "Xanh da trời + xanh chanh" **[Người dùng]**

Các token khai báo trong `@theme` của Tailwind dưới dạng `--color-<tên>`, nên dùng được thành class như `bg-canvas`, `text-ink`, `border-line`, `bg-primary`.

| Tên (class) | Mã | Dùng cho |
|---|---|---|
| `canvas` | `#F4F9FC` | Nền trang |
| `surface` | `#FFFFFF` | Thẻ, bảng, hộp thoại |
| `line` | `#DCEAF3` | Viền |
| `ink` | `#0E2433` | Chữ chính |
| `muted` | `#4F6676` | Chữ phụ (đạt tương phản 4.5:1 trên nền trắng) |
| `primary` | `#0369A1` | Nút chính, mục menu đang chọn, thanh tiến độ |
| `primary-soft` | `#E0F2FE` | Nền mục đang chọn, ảnh đại diện |
| `accent` / `accent-soft` | `#3F6212` / `#E7F7C9` | Điểm nhấn xanh chanh: "Đã áp dụng", "Đang kết nối" |
| `warning` / `warning-soft` | `#92400E` / `#FEF3C7` | "Chờ duyệt", "Sắp hết giờ", "Ngoại tuyến" **[AI]** |
| `danger` / `danger-soft` | `#B42318` / `#FEE4E2` | Xóa dữ liệu, Từ chối, Thất bại, Bị chặn **[AI]** |

Thêm hai màu `--warning` và `--danger` vì app có trạng thái cảnh báo và hành động xóa. Không dùng màu
làm tín hiệu duy nhất: luôn có chữ hoặc icon đi kèm.

### 4.2 Chữ và khoảng cách **[AI]**
- Font **Be Vietnam Pro** (Google Fonts), các độ đậm 400/500/600/700. Số liệu dùng `tabular-nums` để số không nhảy khi thay đổi.
- Cỡ chữ: 12 / 14 (chữ thường) / 16 / 20 / 24 / 32 (số lớn trên thẻ).
- Khoảng cách theo bước 4px: 4, 8, 12, 16, 24, 32. Bo góc: 8px (nút, ô nhập), 12px (thẻ), 16px (hộp thoại).
- Đổ bóng rất nhẹ, chỉ dùng cho hộp thoại và cửa sổ nổi. Thẻ chỉ dùng viền.

### 4.3 Chuyển động **[AI]**, chi tiết theo skill `emil-design-eng` lúc làm
- Ngắn, từ 150 đến 250ms, kiểu ease-out. Chỉ đổi `transform` và `opacity`.
- Hộp thoại và cửa sổ của trẻ: mờ dần vào và phóng nhẹ từ 0.96. Popup khay hệ thống trượt lên từ góc phải dưới.
- Nút khi nhấn thu nhẹ còn 0.97. Không dùng hiệu ứng phát sáng hay nảy.
- Tôn trọng `prefers-reduced-motion`: người dùng bật giảm chuyển động thì bỏ hết hiệu ứng.

## 5. Cách hoạt động bên dưới

### 5.1 Kho dữ liệu mẫu (đóng vai "máy chủ giả")
- `types.ts` khai báo kiểu dữ liệu (Trẻ, Thiết bị, Yêu cầu, Lệnh, Dòng nhật ký…).
- Một file `seed.ts` chứa dữ liệu ban đầu, lấy đúng số liệu trong wireframe (Bé An, Bé Minh, quota 4 giờ, các yêu cầu, nhật ký…).
- `store.tsx` giữ toàn bộ dữ liệu bằng React Context + `useReducer`. Mọi thay đổi đi qua một **action** có tên
  (vd `approveRequest`, `sendTimeRequest`, `deleteChildData`). Các action này về sau sẽ ứng với API của backend.
- Mỗi action quan trọng tự ghi một dòng vào **nhật ký truy cập**, tương ứng `/audit` của server. Việc phụ huynh **xem**
  Báo cáo hoặc Nhật ký cũng được ghi lại, để trẻ thấy trong Màn hình minh bạch.
- Lưu vào `localStorage` sau mỗi thay đổi. Nghe sự kiện `storage` để **hai tab trình duyệt đồng bộ với nhau**:
  mở tab phụ huynh và tab máy của trẻ cạnh nhau, bấm bên này thì bên kia đổi theo, giống hai máy thật.
- Màn hình minh bạch và dashboard dùng **chung các hàm đọc dữ liệu** (selector), để đảm bảo Quy định 4 ngay trong code.

### 5.2 Đồng hồ giả lập
Giờ hiện tại cố định là **Thứ Năm 22/10/2026, 20:30**. Wireframe ghi "23/10 Thứ Năm", nhưng 23/10/2026 thật ra là Thứ Sáu,
nên lùi về 22/10 cho khớp lịch. Mọi ngày giờ khác (5 phút trước, T4 20:10…) tính lùi từ mốc này. Nhờ vậy lần trình bày nào cũng giống nhau. **[AI]**

### 5.3 Giả lập "lệnh" xuống máy của trẻ
Khi phụ huynh duyệt yêu cầu, cộng giờ hoặc xóa dữ liệu, kho tạo một **lệnh** chạy qua các trạng thái
`Đã gửi → Máy trẻ đã nhận → Đã áp dụng`, mỗi bước cách nhau khoảng 0.6 giây.
Nếu máy của trẻ đang **ngoại tuyến** thì lệnh dừng ở "Đã gửi" cho tới khi bật trực tuyến lại (wireframe `quan-ly/08`, `10`).
Phụ huynh có thể "Hủy lệnh" khi lệnh còn chờ. **[AI]**

### 5.4 Bảng điều khiển demo (chỉ ở bản bấm thử) **[AI]**
Một nút nhỏ có nhãn rõ "Công cụ demo", gấp gọn ở góc màn máy của trẻ, dùng để gây ra các tình huống khi trình bày:
- Cộng thêm 15 phút sử dụng · Dùng hết quota (hiện màn Hết giờ)
- Mở "Trò chơi A" (hiện màn Ứng dụng bị chặn) · Vào `game-online.example` (hiện màn Trang web bị chặn)
- Nhảy tới 20:50 (hiện lời nhắc sắp tới giờ ngủ)
- Máy trẻ: trực tuyến / ngoại tuyến
- Đặt lại dữ liệu mẫu

Đây không phải tính năng của sản phẩm. Phải có chữ ghi rõ là công cụ demo để không ai hiểu nhầm.

### 5.5 Đăng nhập giả **[Đoán]**
- Tài khoản mẫu: số `0912 345 678` hoặc tên `an.me`, mật khẩu `matkhau123` (ghi trong Công cụ demo).
- Đăng ký kiểm tra đúng các lỗi trong wireframe: số điện thoại không hợp lệ (phải 10 số, bắt đầu bằng 0),
  tên đăng nhập đã dùng (`an.me`), tên đăng nhập phải có ít nhất một chữ cái, mật khẩu nhập lại không khớp.
- "Tiếp tục với Google" mở hộp chọn tài khoản giả (`tenminhhoa@gmail.com`). Tài khoản chưa có thì hỏi tạo mới rồi sang Thêm thiết bị.
  Đã có thì vào Tổng quan.
- Quên mật khẩu: nhập mã 6 số bất kỳ thì được. Đếm ngược "Gửi lại mã sau 00:45".

## 6. Các màn

Đường dẫn chia làm 3 vùng. Trang `/` là màn mở đầu, có 2 nút lớn "Dashboard phụ huynh" và "Máy của trẻ",
kèm gợi ý mở hai tab cạnh nhau. **[AI]**

**Tài khoản** `/dang-nhap` … (wireframe `dang-ky-dang-nhap/01–10`)
Đăng ký (cả lỗi và đang tạo) · Đăng nhập (cả lỗi) · Tiếp tục với Google · Xác nhận tạo tài khoản Google · Quên mật khẩu · Nhập mã · Đặt mật khẩu mới.

**Phụ huynh** `/phu-huynh/...`: có menu trái như wireframe, chọn trẻ ở thanh trên.
| Màn | Wireframe |
|---|---|
| Tổng quan (nút "Xem như trẻ" mở Màn hình minh bạch) | `tong-quan-wireframe` |
| Trẻ em và thiết bị, hộp Xóa toàn bộ dữ liệu, trạng thái đang xóa | `quan-ly/03`, `09`, `10` |
| Thêm thiết bị: 4 bước (Thông tin trẻ, Đồng thuận, Mã ghép nối, Hoàn tất) | `them-thiet-bi/01–03`, `05` |
| Yêu cầu: tab Đang chờ và Đã xử lý, lọc theo loại | `quan-ly/04`, `08` |
| Quota và lịch tuần | `quan-ly/01` |
| Ứng dụng và tên miền | `quan-ly/02` |
| Báo cáo, kèm trạng thái chưa có dữ liệu | `quan-ly/05`, `07` |
| Nhật ký truy cập | `quan-ly/06` |
| Cài đặt và đồng thuận: mở thẳng màn Chính sách (theo đường dẫn trong wireframe) | `chinh-sach/01` |

**Máy của trẻ** `/may-tre/...`: giả lập màn hình Windows, có thanh tác vụ và biểu tượng đồng hồ ở khay hệ thống.
| Màn | Wireframe |
|---|---|
| Popup đồng hồ ở khay hệ thống | `man-hinh-tre/01` |
| Cửa sổ Xin thêm giờ, rồi 3 trạng thái chờ / được duyệt / bị từ chối | `man-hinh-tre/02`, `03` |
| Hết giờ (toàn màn hình) | `man-hinh-tre/04` |
| Ứng dụng bị chặn · Trang web bị chặn | `man-hinh-tre/05`, `07` |
| Màn hình minh bạch (Hôm nay / 7 ngày) | `man-hinh-tre/06` |
| Nhắc sắp hết giờ | `man-hinh-tre/08` |
| Chính sách của trẻ, kèm Gửi yêu cầu thu hồi và Gỡ app | `chinh-sach/02` |
| Nhập mã ghép nối, rồi màn đồng thuận trên máy trẻ | `them-thiet-bi/04` |

Luồng ghép nối chạy thật giữa hai bên: phụ huynh tạo mã ở bước 3, trẻ nhập đúng mã và bấm "Mình đồng ý",
rồi màn của phụ huynh tự chuyển sang bước 4.

Một số điều AI tự chọn thêm: **[AI]**
- Màn máy của trẻ mặc định là "Máy tính của An" (Bé An). Màn nhập mã ghép nối giả lập **một máy mới chưa cài**,
  mở bằng nút trong Công cụ demo.
- "Xem như trẻ" ở Tổng quan mở Màn hình minh bạch của trẻ đang chọn, ngay trong dashboard và chỉ để đọc.
- Yêu cầu "Xin phép mở trang" (từ màn Trang web bị chặn) là một loại riêng: **Xin mở trang web**,
  có thêm một bộ lọc bên cạnh 3 bộ lọc trong wireframe.

## 7. Trạng thái rỗng, lỗi và trường hợp biên cần làm
- Báo cáo chưa có dữ liệu (sau khi xóa dữ liệu, hoặc máy mới ghép nối).
- Trẻ đã có một yêu cầu đang chờ thì chưa gửi thêm được, có nút "Hủy yêu cầu".
- Trẻ gửi yêu cầu thu hồi: phụ huynh **chỉ có nút "Xác nhận thu hồi"**, không có nút từ chối (Quy định 4).
  Sau khi thu hồi, máy ngừng ghi và Công cụ demo không cộng giờ được nữa.
- Trẻ bấm Gỡ app: hiện hộp xác nhận. Gỡ xong thì biểu tượng khay biến mất, phụ huynh thấy "Đã gỡ app".
- Lệnh bị "Thất bại" có nút "Gửi lại".
- Khung giờ chồng nhau trong lịch tuần thì hiện cảnh báo.
- Mã ghép nối hết hạn thì có nút "Tạo mã mới".
- Phím Tab đi đúng thứ tự, có viền focus thấy rõ, mọi nút icon đều có `aria-label`.

## 8. Thứ tự làm
Mỗi bước đều theo Quy định 3: giải thích, hỏi tối đa 3 câu, chờ bạn nói "ổn" rồi mới viết code. Xong mỗi bước thì chạy thử trên trình duyệt.
1. Khung dự án: Vite, token màu và font, các mảnh dùng chung (nút, thẻ, hộp thoại…), kho dữ liệu mẫu, màn `/`.
2. Khung dashboard phụ huynh (menu, thanh trên) và màn Tổng quan.
3. Máy của trẻ: màn hình giả, khay hệ thống, Xin thêm giờ, Màn hình minh bạch, Công cụ demo. Sau bước này đã chạy được luồng xin giờ / duyệt giữa hai tab.
4. Yêu cầu, Quota và lịch tuần, Ứng dụng và tên miền.
5. Trẻ em và thiết bị, Thêm thiết bị và ghép nối, Xóa dữ liệu.
6. Báo cáo, Nhật ký truy cập, Chính sách hai bên, thu hồi và gỡ app, các màn chặn và nhắc của trẻ.
7. Tài khoản (đăng ký, đăng nhập, Google, quên mật khẩu).
8. Rà soát độ hoàn thiện bằng `emil-design-eng`, rồi chạy thử golden path và các trường hợp biên.

## 9. Để lại cho người làm quyết định
Tên biến, cách chia file con trong mỗi màn, số liệu mẫu phụ (miễn khớp với wireframe), và câu chữ
nhỏ khi wireframe chưa ghi (giữ giọng thân thiện; với trẻ thì xưng "bạn", gọi phụ huynh là "bố mẹ").
