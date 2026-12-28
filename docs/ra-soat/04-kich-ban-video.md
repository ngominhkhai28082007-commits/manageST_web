# Kịch bản video demo: duyệt hết tính năng của web theo checklist từ trên xuống dưới

> **Cập nhật 28/12/2026:** thầy yêu cầu video đăng **YouTube**, **có hình sinh viên**, chỉ nộp link trong file báo cáo. File này là bản **ngắn 7 phút**. Bản **đầy đủ mọi tính năng, chia từng task** ở [`07-kich-ban-youtube.md`](07-kich-ban-youtube.md).

> Video do **nhóm tự quay**; file này chỉ đưa ra **kịch bản và checklist** để quay đủ mọi tính năng của web (bản ngắn **5 đến 7 phút**, có phụ đề hoặc thuyết minh tiếng Việt).
> Mọi thao tác và tên nút dưới đây **đã được mình chạy thử trên web ở chế độ bản bấm thử** (ngày 2026-11-17, Chrome tự động hóa, địa chỉ `http://127.0.0.1:5173`). Mục 4 ghi rõ chỗ nào đã bấm đủ, chỗ nào mới mở, chỗ nào **chưa thử** (nhóm thử trước khi quay).
> Thứ tự đi theo **thanh menu của web từ trên xuống**: trang công khai, tài khoản, chín mục của phụ huynh, rồi máy của trẻ.

## 1. Mục tiêu và ràng buộc

| Mục | Quy định |
|---|---|
| Độ dài | 5 đến 7 phút. Kịch bản dưới đây dài khoảng **6 phút 55 giây**: rất sát. Xem mục 6 để biết cắt gì nếu vượt |
| Ngôn ngữ | Thuyết minh tiếng Việt, hoặc phụ đề tiếng Việt (nên có cả hai) |
| Phạm vi | Mọi tính năng của **web**: 64 mục ở checklist (mục 4) |
| Trung thực | Nói rõ: tab "máy trẻ" của web **mô phỏng** agent. Agent thật đã có chặn thật và DNS proxy trong mã, nhưng chỉ nói "đã chạy thử" những phần thành viên A đã kiểm trên máy thật (mục 7) |
| Nộp | Link YouTube dán vào `[Dán link YouTube]` ở bìa `docs/BaoCao.docx`. Không nộp tệp video |
| Hình sinh viên | Cả nhóm lên hình ở đầu S1 và cuối S11 |

## 2. Chuẩn bị trước khi quay

**Chạy web (chế độ bản bấm thử, đủ dữ liệu mẫu, không cần máy chủ):**

```bash
cd web
npm install        # lần đầu
npm run dev
```

Mở `http://localhost:5173`. **Nếu trình duyệt báo `ERR_NETWORK_IO_SUSPENDED` thì mở bằng `http://127.0.0.1:5173`** (mình đã gặp một lần, máy chủ vẫn trả 200).
Tài khoản mẫu: `an.me` hoặc `0912 345 678`, mật khẩu `matkhau123`. Đồng hồ giả: **thứ Năm 22/10/2026, 20:30**; nói câu này khi thấy ngày giờ trên thanh tác vụ của máy trẻ.

**Bố trí màn hình:** hai cửa sổ trình duyệt cạnh nhau (phím `Windows` cộng mũi tên trái hoặc phải). **Trái** là phụ huynh, **phải** là máy trẻ (`/may-tre`). Hai cửa sổ dùng chung `localStorage` nên đổi bên này thì bên kia tự cập nhật. Nên đặt thu phóng 110% cho chữ rõ; ẩn thanh dấu trang; tắt thông báo hệ thống; đóng các tab có thông tin cá nhân.

**Trước mỗi lần quay thử, bấm "Đặt lại dữ liệu mẫu"** (Công cụ demo ở máy trẻ) để dữ liệu về như ban đầu. Nút này cũng **đăng xuất phụ huynh**: đăng nhập lại trước khi quay tiếp.

**Phần máy chủ thật (cảnh S11, tùy chọn):**

```powershell
# cửa sổ 1: máy chủ (cổng 8000)
cd D:\Projects\manageST_web\server
$env:OGK_DEV_MODE = "1"
.venv\Scripts\python.exe -m uvicorn ogk_server.main:create_app --factory --port 8000
# cửa sổ 2: web nối máy chủ thật, rồi mở http://localhost:5173 (đúng là localhost vì CORS)
cd D:\Projects\manageST_web\web
npm run dev:api
```

Chế độ này **không có dữ liệu mẫu**: phải đăng ký tài khoản mới; số liệu lấy bằng "Cộng 15 phút sử dụng" trong Công cụ demo.

**Công cụ quay:** OBS Studio (khuyên dùng) hoặc thanh Game Bar của Windows (`Windows` cộng `Alt` cộng `R`, chỉ quay được cửa sổ ứng dụng). Quay 1080p, 30 khung hình mỗi giây; thu tiếng riêng bằng micro ở nơi yên tĩnh. Tập đọc trước ít nhất một lần.

## 3. Kịch bản theo cảnh

Tổng cộng 11 cảnh. Cột **Ưu** là mức ưu tiên khi phải cắt: **1** bắt buộc giữ, **2** nên giữ, **3** cắt đầu tiên.

### S1. Giới thiệu (0:00 đến 0:25) · Ưu 1 · phủ W01 đến W04

**Mở đầu:** các thành viên lên hình, nói tên, MSSV và tên đồ án (khoảng 10 giây). **Màn hình:** `/` (trang giới thiệu). Bấm lần lượt **Tính năng**, **Cách hoạt động**, **Minh bạch**, **Câu hỏi thường gặp** trên thanh trên cùng, rồi bấm **Đăng nhập**.

**Lời thuyết minh gợi ý:** "Giờ Xanh giúp phụ huynh và con cùng quản lý thời gian dùng máy tính Windows. Khác với phần mềm theo dõi lén, ở đây cần cả bố mẹ và con cùng đồng ý, con luôn thấy biểu tượng app đang chạy, và con xem lại được đúng những gì bố mẹ xem. Em xin đi qua toàn bộ chức năng của web, từ trên xuống dưới."

### S2. Tài khoản phụ huynh (0:25 đến 0:55) · Ưu 2 · phủ W05 đến W09

| Thao tác | Điều cần thấy |
|---|---|
| Vào `/dang-ky`, bấm **Tạo tài khoản** khi để trống | Lỗi từng ô: "Số điện thoại không hợp lệ.", "Nhập tên đăng nhập.", "Mật khẩu cần ít nhất 10 ký tự." |
| Vào `/dang-nhap`, nhập `an.me` và mật khẩu sai, bấm **Đăng nhập** | Một câu chung: "Thông tin đăng nhập không đúng." (không lộ ai có tài khoản) |
| Bấm **Tiếp tục với Google** | Hộp thoại chọn tài khoản, nói rõ là mô phỏng; bấm **Hủy** |
| Bấm **Quên mật khẩu?**, nhập `an.me`, bấm **Gửi mã xác minh** | Màn "Nhập mã xác minh": 6 ô, "Gửi lại mã sau 00:45". Nói: bản thật gửi SMS, bản thử hiện mã ở chế độ phát triển |
| Đăng nhập `an.me` / `matkhau123` | Vào Tổng quan |

**Lời thuyết minh:** "Đăng ký báo lỗi từng ô bằng tiếng Việt. Đăng nhập sai chỉ báo một câu chung. Quên mật khẩu đi ba bước: nhập số điện thoại, nhập mã sáu số, đặt mật khẩu mới. Giờ em đăng nhập bằng tài khoản mẫu."

### S3. Ghép nối có sự đồng ý của hai bên (0:55 đến 1:40) · Ưu 1 · phủ W19, W23, W24, W49, W64

1. Menu **Trẻ em và thiết bị**: chỉ hai trẻ; Bé An có máy "Đang kết nối" và máy "Đã gỡ app"; cột **Đồng thuận** ("Cả hai đã đồng ý (01/10)"). Bé Minh có máy "Chờ trẻ đồng ý".
2. Bấm **Xem mã ghép nối** của Bé Minh: màn **Thêm thiết bị cho trẻ** (bốn bước: Thông tin trẻ, Đồng thuận, Ghép nối, Hoàn tất), **bấm ngay Tạo mã mới** (mã mẫu `4839 15` chỉ có 6 ký tự nên máy trẻ không nhận), thấy mã 8 ký tự, "Mã có hiệu lực tới 20:40", ba dòng trạng thái (Phụ huynh đã đồng ý, Máy của trẻ nhập mã, Trẻ đã đồng ý), nút **Sao chép mã**, **Tạo mã mới**, **Hủy ghép nối**.
3. Bấm **Mở máy của trẻ để thử (tab mới)** (hoặc mở `/may-tre/ghep-noi` ở cửa sổ phải). **Nhập mã 8 ký tự** đang hiện ở màn phụ huynh, bấm **Tiếp tục**. Dòng trạng thái bên phụ huynh đổi thành "Máy của trẻ đã nhập mã".
4. Màn đồng thuận của trẻ: "Bố mẹ muốn quản lý thời gian dùng máy cùng bạn", hai danh sách **Bố mẹ sẽ thấy** và **Bố mẹ sẽ KHÔNG thấy**, ô **Mình đã đọc và hiểu**, nút **Không đồng ý** và **Mình đồng ý**. Tích ô rồi bấm **Mình đồng ý** → "Giờ Xanh đã được kích hoạt trên máy này".
5. Quay lại cửa sổ phụ huynh: tự đổi thành **Đã ghép nối thành công** (Phụ huynh đồng ý 20:18, Trẻ đồng ý 20:30) **mà không tải lại trang**.

**Lời thuyết minh:** "Mỗi trẻ có thể có nhiều máy, kèm trạng thái và việc hai bên đã đồng ý hay chưa. Em mở mã ghép nối: tám ký tự, hết hạn sau mười phút. Bên máy trẻ, trẻ nhập mã rồi đọc bố mẹ sẽ thấy gì và sẽ không thấy gì. Chỉ khi trẻ tự đồng ý, máy mới được kích hoạt. Phía phụ huynh tự cập nhật, không cần tải lại."

### S4. Tổng quan và Yêu cầu (1:40 đến 2:25) · Ưu 1 · phủ W10 đến W18, W25 đến W27

| Thao tác | Điều cần thấy |
|---|---|
| Menu **Tổng quan** | Năm thẻ (Đã dùng hôm nay 2 giờ 15 phút; Còn lại 1 giờ 45 phút; Yêu cầu chờ duyệt 4; Thiết bị trực tuyến 1 / 1; Bị chặn hôm nay); vòng **Quota hôm nay** theo bốn nhóm; **Thời gian dùng 7 ngày** ("Cả ống = quota của ngày"); **Ứng dụng dùng nhiều nhất** |
| Bấm **Duyệt** ở yêu cầu "xin thêm 30 phút" | Ba nấc **Đã gửi, Máy trẻ đã nhận, Đã áp dụng** lần lượt xong; "Quota hôm nay: 4 giờ 30 phút" |
| Bấm **Xem như trẻ** | Hộp thoại "Xem như Bé An" (bản xem trước màn hình của trẻ); bấm **Đóng** |
| Bấm **Chọn trẻ: Bé An** và chuông "Thông báo: N yêu cầu đang chờ" | Đổi giữa hai trẻ; chuông dẫn tới mục Yêu cầu |
| Menu **Yêu cầu** | Các nhãn **Đang chờ / Đã xử lý / Tất cả** và lọc theo loại (Xin thêm giờ, Xin mở ứng dụng, Xin mở trang web, Thu hồi đồng thuận); nút **Từ chối**, **Đổi số phút**, **Duyệt N phút**; **riêng yêu cầu thu hồi chỉ có nút "Xác nhận thu hồi"** |

**Lời thuyết minh:** "Tổng quan cho thấy thời gian đã dùng, còn lại, yêu cầu đang chờ, vòng quota theo nhóm ứng dụng và biểu đồ bảy ngày. Em duyệt một yêu cầu xin thêm giờ: lệnh đi qua ba nấc, đã gửi, máy trẻ đã nhận, đã áp dụng. Phụ huynh có thể đổi số phút hoặc từ chối. Riêng yêu cầu thu hồi đồng thuận chỉ có nút xác nhận: phụ huynh không từ chối được."

### S5. Quota và lịch tuần (2:25 đến 3:05) · Ưu 1 · phủ W28 đến W34

1. Menu **Quota và lịch tuần**: chọn **Giống nhau mọi ngày** rồi **Khác theo ngày**; kéo thanh T7; thấy "Quota (đã gồm giờ được cho thêm)".
2. Ở **Cho thêm giờ hôm nay**, chọn **+1 giờ** rồi bấm **Cho thêm 1 giờ**: ba nấc lệnh hiện ngay và quota tăng.
3. **Nhắc trẻ trước:** chọn 5, 10, 15 hoặc 30 phút.
4. Bấm **Thêm khung giờ**: **Tên khung giờ**, **Loại** (Khóa máy hoặc Chặn trò chơi), **Từ** và **Đến** (nếu Đến nhỏ hơn Từ thì qua nửa đêm), **chọn ít nhất một ngày** (T2 đến CN), bấm **Lưu khung giờ**.
5. Chỉ vào thanh **Hôm nay (Thứ Năm) sẽ như thế này** (Ngủ, Được dùng, Học, vạch "Bây giờ 20:30").
6. Bấm **Lưu thay đổi**; rồi cố rời trang khi còn thay đổi chưa lưu: hộp thoại "Bạn có thay đổi chưa lưu" (**Ở lại để lưu** hoặc **Bỏ thay đổi và rời đi**).

**Lời thuyết minh:** "Quota đặt giống nhau mọi ngày hoặc khác theo ngày; có thể cho thêm giờ ngay hôm nay và chọn mốc nhắc trẻ. Lịch tuần gồm các khung giờ khóa máy hoặc chặn trò chơi, chọn ngày, có thể qua nửa đêm. Thanh bên dưới cho biết hôm nay sẽ như thế nào. Rời trang khi chưa lưu thì app hỏi lại."

### S6. Ứng dụng và tên miền (3:05 đến 3:35) · Ưu 2 · phủ W35 đến W38

1. Menu **Ứng dụng và tên miền**: bộ lọc **Tất cả / Bị chặn / Giới hạn**.
2. Một ứng dụng đổi quy tắc **Cho phép / Giới hạn / Chặn**; với **Giới hạn** nhập số phút (không được vượt quota ngày; dòng gợi ý "Giới hạn/ngày không vượt quota ngày (4 giờ)"). Nhãn **Chặn trong Giờ học** là ứng dụng gắn với một khung giờ.
3. Dòng **Ứng dụng mới cài** ("Chưa phân loại · vẫn tính vào quota") và công tắc **Báo cho phụ huynh khi phát hiện ứng dụng mới**.
4. Phần **Tên miền**: chọn **Chặn danh sách** hoặc **Chỉ cho phép**; ô **Thêm tên miền** (ví dụ `example.org`) rồi **Thêm**; danh sách **Đang chặn (6)** (toàn tên miền `.example`). Bấm **Lưu thay đổi**.

**Lời thuyết minh:** "Mỗi ứng dụng có quy tắc cho phép, giới hạn số phút mỗi ngày, hoặc chặn; ứng dụng mới cài được đánh dấu để phụ huynh phân loại. Tên miền có hai chế độ: chặn theo danh sách hoặc chỉ cho phép danh sách. Dữ liệu mẫu chỉ dùng tên miền example."

### S7. Báo cáo và Nhật ký truy cập (3:35 đến 4:05) · Ưu 1 · phủ W39 đến W44

1. Menu **Báo cáo**: bấm **7 ngày** rồi **30 ngày**. Năm thẻ (Số lần bị chặn; Tổng thời gian; Trung bình mỗi ngày, "Nhiều hơn tuần trước 15 phút"; Ngày dùng nhiều nhất; Yêu cầu xin thêm giờ), biểu đồ **Thời gian dùng theo ngày** (rê chuột vào một ống để xem chi tiết từng nhóm), vòng **Theo nhóm ứng dụng**, **Ứng dụng dùng nhiều nhất**, **Tên miền vào nhiều nhất**, danh sách yêu cầu xin thêm giờ.
2. Menu **Nhật ký truy cập**: lọc **Tất cả / Phụ huynh / Bé An / Hệ thống**; khoảng **7, 30, 90 ngày qua**; phân trang ("Trang 1 / 2 · 18 dòng"). **Chỉ vào hai dòng của phụ huynh "Xem báo cáo" và "Xem nhật ký truy cập"**.

**Lời thuyết minh:** "Báo cáo bảy ngày và ba mươi ngày: tổng thời gian, trung bình, ngày dùng nhiều nhất, biểu đồ theo nhóm, ứng dụng và tên miền nhiều nhất. Nhật ký ghi mọi thay đổi và cả việc phụ huynh xem báo cáo, để trẻ thấy được."

### S8. Máy của trẻ: khay hệ thống và các tình huống (4:05 đến 5:05) · Ưu 1 · phủ W50 đến W57, W62

Chuyển sang cửa sổ phải, `/may-tre`.

| Thao tác | Điều cần thấy |
|---|---|
| Nhìn khay hệ thống (biểu tượng đồng hồ ở góc dưới bên phải) | "Còn lại hôm nay 1 giờ 45 phút", bốn nhóm ứng dụng, "Sắp tới: giờ ngủ ngày thường từ 21:00" |
| Bấm **Công cụ demo** | Dòng "Chỉ có ở bản bấm thử, không phải tính năng của sản phẩm." Đọc to dòng này |
| **Nhảy tới 20:50** | Thông báo góc phải: "Còn 10 phút nữa là tới giờ ngủ ngày thường · Máy sẽ khóa lúc 21:00 và mở lại lúc 08:00 sáng mai." và nút **Xem quy tắc** |
| **Nhảy tới 21:05 (giờ ngủ)** | Màn "Đã tới giờ ngủ" kèm "Vì sao máy bị khóa?" và nút **Màn hình minh bạch** |
| **Đặt lại dữ liệu mẫu**, rồi **Mở Trò chơi A** | Cửa sổ "Trò chơi A đang bị chặn": lý do, "Bạn dùng lại được lúc 21:00", **Xem quy tắc** |
| **Vào game-online.example** | "Không mở được trang này", nút **Xin phép mở trang** |
| **Dùng hết quota hôm nay** | Màn "Đã hết giờ hôm nay": "Đã dùng: 4 giờ · Quota hôm nay: 4 giờ" |
| Muốn **Xin thêm giờ**: trước hết ở cửa sổ phụ huynh **xử lý hai yêu cầu xin giờ đang chờ** (bấm **Từ chối**), vì khi còn yêu cầu chờ nút của trẻ đổi thành **Xem yêu cầu đang chờ** | |
| Ở khay bấm **Xin thêm giờ**, chọn **15 phút**, lý do, bấm **Gửi yêu cầu** | "Đã gửi cho bố mẹ · Đang chờ bố mẹ trả lời..." và nút **Hủy yêu cầu** |
| Cửa sổ phụ huynh: mục **Yêu cầu**, bấm **Duyệt 15 phút** | Máy trẻ hiện "Bố mẹ đã đồng ý · Bố mẹ cho thêm 15 phút." (phần **Còn lại hôm nay**) |

**Lời thuyết minh:** "Giờ sang máy của trẻ. Biểu tượng đồng hồ ở khay cho biết còn bao lâu. Bảng Công cụ demo chỉ có ở bản bấm thử. Nhảy tới 20:50 thì có thông báo còn 10 phút là tới giờ ngủ. 21:05 máy khóa theo lịch và nói rõ vì sao. Mở Trò chơi A thì bị chặn, kèm lý do và giờ dùng lại. Vào một trang trong danh sách chặn thì không mở được, nhưng có nút xin phép. Dùng hết quota thì hiện màn hình hết giờ. Trẻ có thể xin thêm giờ, và nhận kết quả ngay khi phụ huynh duyệt. **Đây là mô phỏng trên web; ứng dụng thật trên Windows em chiếu ở phần cuối.**"

### S9. Màn hình minh bạch, Chính sách của trẻ, thu hồi (5:05 đến 5:50) · Ưu 1 · phủ W58 đến W61

1. Ở khay bấm **Màn hình minh bạch**: "Những gì bố mẹ đang xem về bạn" ("Đây là đúng dữ liệu bố mẹ thấy trên dashboard"); các tab **Hôm nay / 7 ngày / 30 ngày**; **Yêu cầu của bạn**; và **Bố mẹ đã xem dữ liệu của bạn** (đây là điểm nhấn: danh sách "Bố mẹ xem Báo cáo", "Bố mẹ duyệt một yêu cầu...").
2. Bấm **Chính sách**: **Bố mẹ thấy gì**, **Bố mẹ không thấy gì**, **Quyền của bạn**, **Bạn muốn dừng?**, dòng "Bạn đã đồng ý lúc 20:15, 01/10/2026."
3. **Thu hồi:** ở cửa sổ phụ huynh, mục **Yêu cầu**, bấm **Xác nhận thu hồi** (yêu cầu thu hồi của trẻ có sẵn trong dữ liệu mẫu). Máy trẻ hiện **"Đã thu hồi đồng thuận · Bố mẹ đã xác nhận thu hồi. Giờ Xanh đã ngừng ghi dữ liệu trên máy này. Dữ liệu cũ tự xóa sau tối đa 90 ngày."**
4. Bấm **Đặt lại dữ liệu mẫu** để quay tiếp.

> **Hai nút chỉ thấy được khi KHÔNG có yêu cầu thu hồi đang chờ:** **Gửi yêu cầu thu hồi** (hộp thoại "Gửi yêu cầu thu hồi đồng thuận?", có ô lời nhắn, ghi "Bố mẹ chỉ xác nhận, không từ chối được") và **Gỡ app** (hộp thoại "Gỡ app khỏi máy này?"). Trong dữ liệu mẫu đã có sẵn một yêu cầu thu hồi đang chờ nên hai nút này **bị ẩn**. Muốn quay chúng ở bản bấm thử: ghép nối máy của Bé Minh (S3) rồi mở `/may-tre?may=device-minh-pc`; ở đó còn có **Bố mẹ gỡ app bằng mật khẩu**. Không thì nói bằng lời và chiếu mục "Bạn muốn dừng?" của Chính sách.

**Lời thuyết minh:** "Màn hình minh bạch cho trẻ xem đúng dữ liệu bố mẹ xem, kể cả danh sách những lần bố mẹ đã xem. Trong Chính sách, trẻ thấy bố mẹ thấy gì, không thấy gì, và có hai lựa chọn: gửi yêu cầu thu hồi hoặc tự gỡ app. Khi phụ huynh xác nhận thu hồi, máy trẻ ngừng ghi ngay."

### S10. Cài đặt và đồng thuận của phụ huynh, xóa dữ liệu (5:50 đến 6:20) · Ưu 2 · phủ W20 đến W22, W45 đến W48

1. Menu **Cài đặt và đồng thuận**: mục lục bảy phần; bảng **Dữ liệu thu thập** (cột Dữ liệu, Dùng để làm gì, Ai xem được); **Dữ liệu không thu thập**; **Lưu trữ và bảo mật** ("Dữ liệu lưu 90 ngày, sau đó tự xóa"); **Quyền của trẻ**; **Thu hồi và gỡ app**; **Thiết bị của Bé An** với hai nút **Thu hồi đồng thuận** và **Gỡ thiết bị**; **Lịch sử đồng thuận** (hai dòng, bản 1.2).
2. Menu **Trẻ em và thiết bị**: bấm **Sửa** (đổi tên hoặc năm sinh, việc này được ghi nhật ký để trẻ thấy); bấm **Xóa toàn bộ dữ liệu**: hộp thoại "Xóa toàn bộ dữ liệu của Bé An?... **Vẫn được giữ: quota, lịch tuần, danh sách ứng dụng và tên miền, nhật ký truy cập.** Bé An sẽ thấy việc xóa này trong nhật ký và Màn hình minh bạch." Bấm nút xóa; thấy "Chưa có dữ liệu để xóa."; sang máy trẻ mở **Màn hình minh bạch**: **0 phút** và dòng "**Bố mẹ xóa toàn bộ dữ liệu của bạn**".

**Lời thuyết minh:** "Phụ huynh có mục Cài đặt và đồng thuận nêu rõ dữ liệu thu thập, mục đích, ai xem được, thời hạn chín mươi ngày và lịch sử đồng thuận của hai bên. Nút Xóa toàn bộ dữ liệu xóa trên máy chủ và máy trẻ; trẻ thấy việc xóa trong Màn hình minh bạch."

### S11. Máy chủ thật, agent, test và kết luận (6:20 đến 6:55) · Ưu 2 · phủ W63

1. **Máy chủ thật** (đã chuẩn bị ở mục 2): đăng ký tài khoản mới, thêm thiết bị, ghép nối ở tab thứ hai, "Công cụ demo" bấm **Cộng 15 phút sử dụng**, ở máy trẻ **Xin thêm giờ**, phụ huynh **Duyệt**: máy trẻ nhận **sau khoảng một giây** nhờ WebSocket. (Tab nền có thể chậm tới ~10 giây: để tab đang quay ở phía trước.)
2. **Agent Windows thật** (ngắn, vài giây): ở cửa sổ dòng lệnh, chiếu `python -m ogk_agent status` hoặc cửa sổ Tray, nói "ghép nối có đồng ý của trẻ, đếm giờ bằng cảm biến Windows thật, biểu tượng ở khay". Nếu A đã cài dịch vụ xong: chiếu thêm `sc query GioXanhAgent` (RUNNING) và ảnh `nslookup` tên bị chặn ra `Non-existent domain` (xem mục 7).
3. **Test:** chiếu ba dòng tổng kết `229 passed`, `227 passed`, `438 passed` (tổng 894; nếu lúc quay ra số khác thì đọc theo màn hình).
4. **Kết luận thẳng thắn** (đọc to): "Nhóm đã cài và thử trên máy Windows thật, và thử giữa hai máy qua Wi-Fi. Chưa thử trên máy thật: khóa khi hết quota, khởi động từ USB và gỡ dịch vụ. VPN vượt được bộ lọc tên miền." Bỏ mục nào đã thử được trước khi quay.
5. **Kết thúc:** các thành viên lên hình, nói phần mình phụ trách và cảm ơn thầy.

**Lời thuyết minh:** "Ngoài chế độ mô phỏng, web nối được máy chủ thật: bấm duyệt thì máy trẻ nhận sau khoảng một giây nhờ WebSocket. Agent Windows có đủ năm lát: ghép nối có đồng ý của trẻ, đếm giờ bằng cảm biến thật, chặn thật, dịch vụ Windows và DNS proxy. Nhóm có tám trăm chín mươi bốn test đều đạt. Phần nhóm nói thẳng: VPN vượt được bộ lọc tên miền, và việc khóa máy khi hết quota chưa thử trên máy thật."

## 4. Checklist tính năng của web, từ trên xuống dưới

Tích vào cột **Đã quay** khi video có cảnh tương ứng. Cột **Đã thử** là kết quả mình chạy thử ngày 2026-11-17: **Đủ** (đã bấm hết các thao tác chính), **Mở** (đã mở màn nhưng chưa bấm hết), **Chưa** (chưa thử: nhóm thử trước khi quay).

### Trang công khai và tài khoản

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W01 | Trang giới thiệu (nút **Tạo tài khoản phụ huynh**, **Xem cách hoạt động**) | `/` | S1 | Đủ | [ ] |
| W02 | Thanh điều hướng Tính năng, Cách hoạt động, Minh bạch, Câu hỏi thường gặp | `/` | S1 | Mở | [ ] |
| W03 | Trang chọn bên (dashboard phụ huynh hoặc máy của trẻ) | `/vao` | S1 | Chưa | [ ] |
| W04 | Chính sách công khai | `/chinh-sach` | S1 | Chưa | [ ] |
| W05 | Đăng ký, báo lỗi từng ô | `/dang-ky` | S2 | Đủ | [ ] |
| W06 | Đăng nhập, câu báo lỗi chung | `/dang-nhap` | S2 | Đủ | [ ] |
| W07 | Tiếp tục với Google (hộp thoại chọn tài khoản, mô phỏng) | `/dang-nhap` | S2 | Mở | [ ] |
| W08 | Quên mật khẩu, Nhập mã (6 ô, đếm ngược gửi lại), Đặt mật khẩu mới | `/quen-mat-khau/...` | S2 | Mở (tới bước nhập mã) | [ ] |
| W09 | Đăng xuất (nút ở thanh menu trái) | thanh menu | S2 | Chưa | [ ] |

### Phụ huynh: Tổng quan

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W10 | Năm thẻ số liệu (đã dùng, còn lại, yêu cầu chờ duyệt, thiết bị trực tuyến, bị chặn) | `/phu-huynh/tong-quan` | S4 | Đủ | [ ] |
| W11 | Yêu cầu xin thêm giờ: **Duyệt**, **Từ chối**; ba nấc lệnh; **Gửi lại** khi thất bại | Tổng quan | S4 | Đủ (Gửi lại: Chưa) | [ ] |
| W12 | Vòng **Quota hôm nay** theo bốn nhóm | Tổng quan | S4 | Đủ | [ ] |
| W13 | Ống **Thời gian dùng 7 ngày** | Tổng quan | S4 | Đủ | [ ] |
| W14 | **Ứng dụng dùng nhiều nhất** và liên kết **Xem báo cáo đầy đủ** | Tổng quan | S4 | Đủ | [ ] |
| W15 | Nút **Xem như trẻ** (hộp thoại xem trước) | Tổng quan | S4 | Mở | [ ] |
| W16 | **Chọn trẻ** (đổi giữa Bé An và Bé Minh) | thanh trên | S4 | Mở | [ ] |
| W17 | Chuông "Thông báo: N yêu cầu đang chờ" | thanh trên | S4 | Mở | [ ] |
| W18 | Cảnh báo "Có yêu cầu thu hồi đồng thuận" và **Xem và xử lý** | Tổng quan | S4 | Mở | [ ] |

### Phụ huynh: Trẻ em và thiết bị, Yêu cầu

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W19 | Danh sách trẻ và thiết bị, trạng thái, cột Đồng thuận | `/phu-huynh/tre-em` | S3 | Đủ | [ ] |
| W20 | **Sửa** thông tin trẻ (ghi nhật ký) | Trẻ em | S10 | Đủ | [ ] |
| W21 | **Xóa toàn bộ dữ liệu** (hộp thoại nêu phần được giữ; trẻ thấy việc xóa) | Trẻ em | S10 | Đủ | [ ] |
| W22 | **Xóa khỏi danh sách** (thiết bị đã gỡ) | Trẻ em | S10 | Chưa | [ ] |
| W23 | **Thêm thiết bị** và **Thêm trẻ**: bốn bước Thông tin trẻ, Đồng thuận, Ghép nối, Hoàn tất | `/phu-huynh/them-thiet-bi` | S3 | Mở (chỉ bước 1) | [ ] |
| W24 | **Xem mã ghép nối**: mã 8 ký tự, hạn 10 phút, **Sao chép mã**, **Tạo mã mới**, **Hủy ghép nối**, ba dòng trạng thái tự cập nhật | `...?may=` | S3 | Đủ (Sao chép/Tạo mã mới/Hủy: Chưa) | [ ] |
| W25 | Lọc yêu cầu: **Đang chờ / Đã xử lý / Tất cả** và theo loại | `/phu-huynh/yeu-cau` | S4 | Mở (chưa bấm các nhãn lọc) | [ ] |
| W26 | **Duyệt**, **Đổi số phút**, **Từ chối** (xin giờ, mở ứng dụng, mở trang web) | Yêu cầu | S4 | Đủ | [ ] |
| W27 | Thu hồi đồng thuận: **chỉ có "Xác nhận thu hồi"** | Yêu cầu | S4, S9 | Đủ | [ ] |

### Phụ huynh: Quota và lịch tuần, Ứng dụng và tên miền

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W28 | Quota **Giống nhau mọi ngày** và **Khác theo ngày** (T2 đến CN) | `/phu-huynh/quota-lich` | S5 | Đủ | [ ] |
| W29 | Thẻ **Hôm nay** (quota đã gồm giờ thêm, đã dùng theo nhóm) | Quota | S5 | Đủ | [ ] |
| W30 | **Cho thêm giờ hôm nay** (+15 phút, +30 phút, +1 giờ) | Quota | S5 | Đủ | [ ] |
| W31 | **Nhắc trẻ trước** 5, 10, 15, 30 phút | Quota | S5 | Mở | [ ] |
| W32 | Lịch tuần: **Thêm khung giờ** (Khóa máy hoặc Chặn trò chơi, Từ, Đến, chọn ngày), **Sửa**, **Xóa** | Quota | S5 | Đủ (Sửa, Xóa: Chưa) | [ ] |
| W33 | Thanh **Hôm nay (Thứ Năm) sẽ như thế này** và vạch "Bây giờ" | Quota | S5 | Đủ | [ ] |
| W34 | **Lưu thay đổi** và hộp thoại rời trang khi chưa lưu | Quota | S5 | Đủ | [ ] |
| W35 | Bộ lọc ứng dụng **Tất cả / Bị chặn / Giới hạn** | `/phu-huynh/ung-dung` | S6 | Mở | [ ] |
| W36 | Quy tắc ứng dụng **Cho phép / Giới hạn / Chặn**, số phút mỗi ngày, "Chặn trong Giờ học" | Ứng dụng | S6 | Đủ | [ ] |
| W37 | **Ứng dụng mới cài** và công tắc báo khi phát hiện ứng dụng mới | Ứng dụng | S6 | Mở | [ ] |
| W38 | Tên miền: **Chặn danh sách / Chỉ cho phép**, **Thêm tên miền**, danh sách đang chặn | Ứng dụng | S6 | Đủ | [ ] |

### Phụ huynh: Báo cáo, Nhật ký, Cài đặt và đồng thuận

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W39 | **7 ngày / 30 ngày** và năm thẻ tóm tắt | `/phu-huynh/bao-cao` | S7 | Đủ | [ ] |
| W40 | Ống xếp chồng **Thời gian dùng theo ngày** (rê chuột xem chi tiết) | Báo cáo | S7 | Đủ (rê chuột: Chưa) | [ ] |
| W41 | Vòng **Theo nhóm ứng dụng** | Báo cáo | S7 | Đủ | [ ] |
| W42 | **Ứng dụng dùng nhiều nhất**, **Tên miền vào nhiều nhất**, danh sách yêu cầu xin thêm giờ | Báo cáo | S7 | Đủ | [ ] |
| W43 | Lọc nhật ký theo người và theo **7/30/90 ngày qua**, phân trang | `/phu-huynh/nhat-ky` | S7 | Mở (chưa bấm các nhãn lọc) | [ ] |
| W44 | Dòng "Xem báo cáo", "Xem nhật ký truy cập" của phụ huynh | Nhật ký | S7 | Đủ | [ ] |
| W45 | Mục lục, bảng **Dữ liệu thu thập**, **Dữ liệu không thu thập** | `/phu-huynh/chinh-sach` | S10 | Đủ | [ ] |
| W46 | **Lưu trữ và bảo mật** (HTTPS, 90 ngày), **Quyền của trẻ**, **Thu hồi và gỡ app** | Chính sách | S10 | Đủ | [ ] |
| W47 | **Thiết bị của Bé An** với nút **Thu hồi đồng thuận** và **Gỡ thiết bị** | Chính sách | S10 | Mở (chưa bấm) | [ ] |
| W48 | **Lịch sử đồng thuận** của hai bên (bản 1.2) | Chính sách | S10 | Đủ | [ ] |

### Máy của trẻ và công cụ trình bày

| ID | Tính năng | Ở đâu | Cảnh | Đã thử | Đã quay |
|---|---|---|---|---|---|
| W49 | Ghép nối phía trẻ: nhập mã 8 ô, đọc đồng thuận, **Mình đồng ý** hoặc **Không đồng ý** | `/may-tre/ghep-noi` | S3 | Đủ (Không đồng ý: Chưa) | [ ] |
| W50 | Khay hệ thống: đồng hồ **Còn lại hôm nay**, bốn nhóm, "Sắp tới: giờ ngủ" | `/may-tre` | S8 | Đủ | [ ] |
| W51 | **Xin thêm giờ** (15 phút, 30 phút, 1 giờ, Khác; lý do; lời nhắn), **Hủy yêu cầu** | Máy trẻ | S8 | Đủ (Hủy, Khác: Chưa) | [ ] |
| W52 | Nhận kết quả: "Bố mẹ cho thêm 15 phút"; trường hợp bị từ chối kèm lời nhắn | Máy trẻ | S8 | Đủ (từ chối: Chưa) | [ ] |
| W53 | Nhắc sắp hết giờ hoặc tới giờ khóa (thông báo góc dưới bên phải) | Máy trẻ | S8 | Đủ | [ ] |
| W54 | Màn **Đã tới giờ ngủ** và **Vì sao máy bị khóa?** | Máy trẻ | S8 | Đủ | [ ] |
| W55 | Màn **Đã hết giờ hôm nay** | Máy trẻ | S8 | Đủ | [ ] |
| W56 | Cửa sổ **Ứng dụng bị chặn** (lý do, giờ dùng lại) | Máy trẻ | S8 | Đủ | [ ] |
| W57 | Cửa sổ **Website bị chặn** và nút **Xin phép mở trang** | Máy trẻ | S8 | Đủ | [ ] |
| W58 | **Màn hình minh bạch** (Hôm nay/7 ngày/30 ngày; yêu cầu của bạn; bố mẹ đã xem dữ liệu của bạn) | Máy trẻ | S9 | Đủ | [ ] |
| W59 | **Chính sách** của trẻ (bố mẹ thấy, không thấy, quyền, "Bạn muốn dừng?") | Máy trẻ | S9 | Đủ | [ ] |
| W60 | **Gửi yêu cầu thu hồi** (hộp thoại, lời nhắn); trẻ thấy "Đã thu hồi đồng thuận" sau khi xác nhận | Máy trẻ | S9 | Một phần (chỉ nhánh phụ huynh xác nhận; nút gửi bị ẩn trong dữ liệu mẫu) | [ ] |
| W61 | **Gỡ app** (hộp thoại "Gỡ app khỏi máy này?") | Máy trẻ | S9, S11 | Chưa (nút bị ẩn trong dữ liệu mẫu; thử bằng máy chủ thật) | [ ] |
| W62 | **Công cụ demo**: Cộng 15 phút, Dùng hết quota, Nhảy giờ, Mở Trò chơi A, Vào trang bị chặn, Cho máy trẻ ngoại tuyến, Đặt lại dữ liệu mẫu | Máy trẻ | S8 | Đủ (Cộng 15 phút, Ngoại tuyến: Chưa) | [ ] |
| W63 | Hai chế độ chạy: bản bấm thử (dữ liệu mẫu) và nối máy chủ thật (`npm run dev:api`) | cả hai | S11 | Mở (bản bấm thử đủ; máy chủ thật: Chưa trong đợt này) | [ ] |
| W64 | Đồng bộ hai tab: đổi bên này, bên kia tự cập nhật | cả hai | S3, S8 | Đủ | [ ] |

> Danh sách 64 mục lập ngày 17/11/2026, trước khi có: nhiệm vụ, khóa ngay, tạm nghỉ, ngân sách theo nhóm, ma trận tuần, nhóm tên miền, đường dẫn, CSV và PDF, xác thực hai bước, gỡ bằng mật khẩu. Các mục đó nằm ở `07-kich-ban-youtube.md`.

## 5. Những lỗi dễ gặp khi quay (đã gặp khi mình thử)

| Hiện tượng | Nguyên nhân và cách xử lý |
|---|---|
| Trình duyệt báo `ERR_NETWORK_IO_SUSPENDED` với `localhost` | Mở bằng `http://127.0.0.1:5173`. Ở chế độ máy chủ thật thì phải dùng `localhost` (CORS); thử tải lại |
| Nút **Xin thêm giờ** của trẻ biến thành **Xem yêu cầu đang chờ** | Đang có yêu cầu xin giờ chờ. Ở phụ huynh bấm **Từ chối** hai yêu cầu xin giờ trong dữ liệu mẫu, rồi quay lại |
| Thêm khung giờ không lưu được | Hộp thoại **bắt buộc chọn ít nhất một ngày** (T2 đến CN) |
| Hộp thoại "Bạn có thay đổi chưa lưu" chặn khi chuyển trang | Bấm **Lưu thay đổi** trước, hoặc **Bỏ thay đổi và rời đi**. Đây là tính năng, có thể quay lại làm điểm nhấn |
| Không thấy nút **Gỡ app** và **Gửi yêu cầu thu hồi** ở máy trẻ | Dữ liệu mẫu đã có yêu cầu thu hồi đang chờ nên hai nút bị ẩn. Dùng máy chủ thật hoặc xác nhận thu hồi trước |
| Ở chế độ máy chủ thật, tab phía sau cập nhật chậm | Trình duyệt làm chậm tab nền: đợi khoảng 10 giây hoặc để tab đang quay ở phía trước |
| Ngày giờ hiển thị 22/10 | Đồng hồ giả của bản bấm thử (thứ Năm 22/10/2026, 20:30). Nói rõ khi thấy |

## 6. Nếu video vượt 7 phút: cắt theo thứ tự này

1. **S2** còn 15 giây: chỉ chiếu đăng ký báo lỗi và đăng nhập sai (bỏ Google và Quên mật khẩu, nói bằng lời).
2. **S6** còn 15 giây: chỉ chiếu đổi quy tắc một ứng dụng và danh sách tên miền.
3. **S10** còn 15 giây: chỉ chiếu hộp thoại **Xóa toàn bộ dữ liệu** và ảnh Màn hình minh bạch của trẻ sau khi xóa.
4. Tăng tốc 1,25 lần các đoạn chỉ điều hướng (không đọc chữ).
5. **S11** bỏ phần chiếu agent, giữ test và kết luận.

Không cắt S1, S3, S4, S5, S7, S8, S9: đó là phần chứng minh đồng thuận, minh bạch, quota, lịch và báo cáo.

## 7. Những điều KHÔNG được nói hay làm trong video

| Không nói | Vì sao |
|---|---|
| "Agent khóa được máy" hoặc "chặn được ứng dụng" khi chưa quay cảnh thật | Mã có chặn thật (`run --enforce`) nhưng cảnh khóa và chặn ở tab "máy trẻ" của web là **mô phỏng**. Chỉ nói "agent thật khóa và chặn" nếu video có cảnh quay agent thật làm việc đó |
| "DNS proxy chặn trên máy thật", "SafeSearch" mà không nói nguồn | **Nói được** vì đã thử thật từ 23 đến 30/11/2026 (`ket-qua-chan-dns.md`); nếu không quay cảnh thật thì nói rõ là kết quả đã đo. Chặn website ở tab web là mô phỏng |
| "Chạy được trên điện thoại" | **Nói được** (từ 22/11/2026 dashboard dùng được ở 390 px), nhưng chỉ khi video có cảnh thu nhỏ cửa sổ hoặc dùng chế độ thiết bị của Chrome |
| "Đăng nhập Google thật", "gửi SMS thật" | Cả hai đang giả lập |
| Con số độ trễ, CPU, RAM, sai số đếm giờ | Chỉ nói số **đã đo thật** trong báo cáo kỹ thuật mạng (agent rảnh 0,05% một lõi và 39 MB RAM; chính sách tới máy trẻ 0,375 giây khi có chuông; DNS qua proxy thật thêm khoảng 1,5 ms ở p50; đo trên một máy; sai số đếm giờ +0,2 giây trong một giờ đo thật ngày 26/11/2026, một lần, so với đồng hồ máy). Nói kèm "một lần đo", không nói "đã bấm tay" |
| Bất kỳ thông tin cá nhân thật nào trên màn hình | Chỉ dùng tài khoản mẫu `an.me`; che email, số điện thoại thật |

## 8. Phụ đề, xuất file và kiểm tra cuối

- **Phụ đề tiếng Việt** (đề: "phụ đề hoặc thuyết minh"): viết bằng đúng lời thuyết minh ở mục 3; đặt mỗi dòng 1 đến 2 câu, không quá 42 ký tự mỗi dòng; xuất `.srt` hoặc nhúng cứng vào hình.
- **Xuất file:** MP4, H.264, 1920×1080, 30 khung hình mỗi giây, âm thanh AAC; tải lên YouTube ở chế độ **Không công khai** hoặc **Công khai** (không chọn Riêng tư), mở thử link bằng cửa sổ ẩn danh, rồi dán vào bìa báo cáo.
- **Kiểm tra cuối** (tích khi xong):
  - [ ] Độ dài từ 5:00 đến 7:00.
  - [ ] Cả 64 mục ở mục 4 đều có cảnh, hoặc được nói rõ là "xem tài liệu".
  - [ ] Tiếng rõ, không ồn; phụ đề khớp tiếng.
  - [ ] Không lộ thông tin cá nhân; không thấy thông báo hệ thống hay tab lạ.
  - [ ] Có câu nói thẳng phần chưa làm (S8 và S11).
  - [ ] Đã xem lại từ đầu đến cuối một lần trên màn hình khác.
