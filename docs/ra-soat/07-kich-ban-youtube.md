# Kịch bản YouTube: review toàn bộ Giờ Xanh theo từng task

Mỗi task là một cảnh ngắn: **Làm** (thao tác), **Thấy** (điều phải hiện trên hình), **Nói** (lời gợi ý). Quay xong task nào thì tích ô đó.

- Nhãn nút lấy từ bản đang chạy ngày 28/12/2026. Task **không có dấu** là đã bấm thử trong bản demo (17/11 hoặc 28/12/2026).
- **(thử trước)**: nhãn và cách làm lấy từ mã hoặc tài liệu, chưa bấm lại trong đợt này. Chạy thử một lần trước khi quay.
- **(chưa kiểm chứng)**: nhóm chưa từng thử trên máy thật. Chỉ đưa vào video nếu lúc quay nó chạy được.
- Phần A đến K quay ở **bản demo**, phần L ở **máy chủ thật**, phần M với **agent thật**.
- Thầy yêu cầu video **có hình sinh viên** và chỉ nộp **link YouTube trong file báo cáo**. Đề thầy gửi không ghi độ dài.

## Chuẩn bị

- [ ] **0.1** Chạy bản demo rồi mở `http://localhost:5173`:

```powershell
cd D:\Projects\manageST_web\web; npm run dev
```

- [ ] **0.2** Mở hai cửa sổ cạnh nhau: trái là phụ huynh, phải là máy trẻ (`/may-tre`). Hai bên tự đồng bộ.
- [ ] **0.3** Ở máy trẻ bấm **Công cụ demo**, **Đặt lại dữ liệu mẫu**. Việc này cũng **đăng xuất phụ huynh**, phải đăng nhập lại bằng `an.me` / `matkhau123`.
- [ ] **0.4** Tắt thông báo Windows, đóng tab riêng tư, ẩn thanh dấu trang, quay 1080p.
- [ ] **0.5** Đồng hồ của bản demo là giả: thứ Năm 22/10/2026, 20:30. Nói câu này khi ngày giờ hiện lần đầu.

## A. Mở đầu

- [ ] **1. Giới thiệu nhóm (có hình sinh viên)**
  - Làm: cả nhóm lên hình. Nói tên, MSSV, tên đồ án, giảng viên.
  - Nói: "Nhóm em làm đồ án Xây dựng ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em. Sản phẩm tên là Giờ Xanh."
- [ ] **2. Vấn đề và ý tưởng**
  - Làm: chiếu Hình 2 (kiến trúc) trong báo cáo.
  - Nói: "Giờ Xanh gồm web cho phụ huynh, máy chủ và ứng dụng chạy trên máy Windows của con. Con luôn biết app đang chạy và thấy đúng những gì bố mẹ thấy."
- [ ] **3. Use case**
  - Làm: chiếu Hình 1 (sơ đồ use case).
  - Nói: "Có 14 chức năng cho ba vai trò. Ghép nối, nhiệm vụ và thu hồi cần cả bố mẹ và con."

## B. Trang công khai và tài khoản

- [ ] **4. Trang giới thiệu**
  - Làm: mở `/`, bấm Tính năng, Cách hoạt động, Minh bạch, Câu hỏi thường gặp.
  - Thấy: trang cuộn tới từng phần.
- [ ] **5. Chọn bên và chính sách công khai**
  - Làm: mở `/vao`, rồi `/chinh-sach`.
  - Thấy: "Bạn muốn xem bên nào?"; bảng dữ liệu thu thập đọc được khi chưa đăng nhập.
- [ ] **6. Trang không tồn tại**
  - Làm: mở `/khong-co`.
  - Thấy: "Chưa có trang này" và nút Về trang đầu.
- [ ] **7. Đăng ký**
  - Làm: mở `/dang-ky`, bấm **Tạo tài khoản** khi để trống.
  - Thấy: lỗi riêng ở từng ô, mật khẩu cần ít nhất 10 ký tự.
- [ ] **8. Đăng nhập sai**
  - Làm: nhập `an.me` với mật khẩu sai, bấm **Hiện** để xem mật khẩu.
  - Thấy: chỉ một câu "Thông tin đăng nhập không đúng."
  - Nói: "App không cho biết tài khoản có tồn tại hay không. Ở máy chủ thật, sai 5 lần thì bị khóa tạm."
- [ ] **9. Đăng nhập Google**
  - Làm: bấm **Tiếp tục với Google**, rồi **Hủy**.
  - Nói: "Phần này là mô phỏng. Khi chạy thật, máy chủ từ chối cách đăng nhập này."
- [ ] **10. Quên mật khẩu**
  - Làm: bấm **Quên mật khẩu?**, nhập `an.me`, **Gửi mã xác minh**, nhập 6 số bất kỳ, đặt mật khẩu mới.
  - Thấy: ba bước, mã 6 số, đếm ngược gửi lại 45 giây.
  - Nói: "Tin nhắn SMS là mô phỏng. Bản demo nhận 6 số bất kỳ; máy chủ thật kiểm mã, hạn 5 phút."
  - Lưu ý: làm xong thì đặt lại dữ liệu mẫu (task 0.3).
- [ ] **11. Đăng nhập đúng**
  - Làm: `an.me` / `matkhau123`.
  - Thấy: vào Tổng quan, menu trái có 9 mục.

## C. Tổng quan

- [ ] **12. Năm thẻ số liệu**
  - Thấy: Đã dùng hôm nay, Còn lại hôm nay, Yêu cầu chờ duyệt, Thiết bị trực tuyến, Bị chặn hôm nay.
- [ ] **13. Biểu đồ**
  - Làm: chỉ vào vòng Quota hôm nay, ống Thời gian dùng 7 ngày, Ứng dụng dùng nhiều nhất.
  - Nói: "Cả ống là quota của ngày, phần tô màu là giờ đã dùng."
- [ ] **14. Lệnh thất bại và gửi lại**
  - Làm: ở thẻ Yêu cầu xin thêm giờ, tìm dòng **Thất bại**, bấm **Gửi lại**.
  - Thấy: ba nấc Đã gửi, Máy trẻ đã nhận, Đã áp dụng.
- [ ] **15. Duyệt ngay ở Tổng quan**
  - Làm: bấm **Duyệt** ở yêu cầu xin 30 phút.
  - Thấy: ba nấc chạy xong, quota tăng thêm 30 phút.
- [ ] **16. Xem như trẻ**
  - Làm: bấm **Xem như trẻ**, rồi **Đóng**.
  - Nói: "Phụ huynh xem trước đúng màn hình minh bạch mà con thấy."
- [ ] **17. Chọn trẻ và chuông**
  - Làm: đổi Bé An sang Bé Minh rồi đổi lại; bấm chuông thông báo.
  - Thấy: số liệu đổi theo trẻ; chuông dẫn tới Yêu cầu.

## D. Trẻ em, thiết bị và ghép nối

- [ ] **18. Danh sách thiết bị**
  - Làm: mở **Trẻ em và thiết bị**.
  - Thấy: trạng thái từng máy và cột Đồng thuận.
- [ ] **19. Thêm trẻ, thêm thiết bị**
  - Làm: bấm **Thêm trẻ**, điền thông tin, **Tiếp tục**, đọc phần đồng thuận, tạo mã. Sau đó **Hủy ghép nối**.
  - Thấy: bốn bước Thông tin trẻ, Đồng thuận, Ghép nối, Hoàn tất.
- [ ] **20. Mã ghép nối**
  - Làm: ở Bé Minh bấm **Xem mã ghép nối**, rồi **bấm Tạo mã mới**. Bấm thêm **Sao chép mã**.
  - Thấy: mã 8 ký tự, hiệu lực 10 phút.
  - Lưu ý: **bắt buộc bấm Tạo mã mới.** Mã có sẵn trong dữ liệu mẫu (4839 15) chỉ có 6 ký tự nên máy trẻ không nhận.
- [ ] **21. Trẻ không đồng ý**
  - Làm: ở cửa sổ phải mở `/may-tre/ghep-noi`, nhập mã, **Tiếp tục**, bấm **Không đồng ý**.
  - Thấy: máy trẻ báo "Bạn đã không đồng ý"; bên phụ huynh hiện "Trẻ chưa đồng ý".
  - Nói: "Con không đồng ý thì app không chạy và không thu thập gì."
- [ ] **22. Trẻ đồng ý**
  - Làm: phụ huynh **Tạo mã mới**; máy trẻ nhập mã, đọc hai danh sách, tích **Mình đã đọc và hiểu**, bấm **Mình đồng ý**.
  - Thấy: "Giờ Xanh đã được kích hoạt trên máy này"; bên phụ huynh tự đổi trạng thái, không cần tải lại.
- [ ] **23. Khóa ngay và mở khóa**
  - Làm: ở máy của An bấm **Khóa ngay**, xác nhận; nhìn máy trẻ; bấm **Mở khóa**.
  - Thấy: máy trẻ hiện "Bố mẹ đã khóa máy" kèm lý do.
- [ ] **24. Tạm nghỉ 2 giờ**
  - Làm: bấm **Tạm nghỉ 2 giờ**, xác nhận; sau đó **Kết thúc tạm nghỉ**.
  - Thấy: "Tạm nghỉ tới 22:30"; máy trẻ nói rõ ứng dụng và trang bị chặn vẫn bị chặn.
- [ ] **25. Sửa thông tin trẻ**
  - Làm: bấm **Sửa**, đổi tên hoặc năm sinh, lưu.
  - Nói: "Việc sửa được ghi nhật ký để con cũng thấy."
- [ ] **26. Xóa thiết bị cũ**
  - Làm: ở Laptop của An bấm **Xóa khỏi danh sách**, xác nhận.

## E. Yêu cầu và nhiệm vụ

- [ ] **27. Lọc yêu cầu**
  - Làm: mở **Yêu cầu**, bấm Đang chờ, Đã xử lý, Tất cả và bốn loại yêu cầu.
- [ ] **28. Đổi số phút rồi duyệt**
  - Làm: ở một yêu cầu xin giờ bấm **Đổi số phút**, nhập số khác, duyệt.
- [ ] **29. Từ chối**
  - Làm: bấm **Từ chối** ở **mọi yêu cầu xin giờ còn chờ**.
  - Lưu ý: còn yêu cầu xin giờ đang chờ thì máy trẻ không gửi được yêu cầu mới (task 46).
- [ ] **30. Yêu cầu thu hồi đồng thuận**
  - Làm: chỉ vào yêu cầu thu hồi, **chưa bấm**.
  - Nói: "Yêu cầu này chỉ có nút Xác nhận thu hồi. Bố mẹ không từ chối được."
- [ ] **31. Giao nhiệm vụ có thưởng**
  - Làm: ở Nhiệm vụ nhập "Dọn bàn học", chọn +15 phút, **Giao nhiệm vụ**. Máy trẻ bấm **Xong rồi**. Phụ huynh bấm **Duyệt +15 phút**.
  - Thấy: "Đã thưởng", quota của trẻ tăng 15 phút. Chỉ thêm nút **Trả lại** và **Hủy**.

## F. Quota và lịch tuần

- [ ] **32. Quota theo ngày**
  - Làm: chọn Giống nhau mọi ngày, rồi Khác theo ngày, kéo thanh T7.
- [ ] **33. Cho thêm giờ hôm nay**
  - Làm: chọn +15 phút, +30 phút hoặc +1 giờ rồi bấm cho thêm.
  - Thấy: ba nấc lệnh, quota hôm nay tăng.
- [ ] **34. Ngân sách theo nhóm ứng dụng**
  - Làm: ở Trò chơi bật **Giới hạn riêng** 45 phút; ở Học tập bật **Không tính vào quota**.
  - Nói: "Hết giờ chơi thì con vẫn học được."
- [ ] **35. Nhắc trước**
  - Làm: chọn 5, 10, 15 hoặc 30 phút.
- [ ] **36. Ma trận cả tuần**
  - Làm: bấm một ô, rồi kéo chuột tô nhiều ô (phần kéo: **thử trước**).
  - Thấy: danh sách khung giờ bên dưới tự cập nhật.
- [ ] **37. Thêm, sửa, xóa khung giờ**
  - Làm: **Thêm khung giờ** (chọn ít nhất một ngày), **Sửa**, **Xóa**, rồi **Hoàn tác**.
  - Thấy: khung đi qua nửa đêm; cảnh báo khi hai khung chồng nhau.
- [ ] **38. Hôm nay sẽ như thế này**
  - Làm: chỉ vào thanh 24 giờ và vạch Bây giờ.
- [ ] **39. Thay đổi chưa lưu**
  - Làm: sửa một mục rồi bấm sang menu khác; chọn **Ở lại để lưu**; bấm **Lưu thay đổi**.
  - Thấy: "Đã áp dụng trên máy của Bé An".

## G. Ứng dụng và tên miền

- [ ] **40. Quy tắc ứng dụng**
  - Làm: lọc Tất cả, Bị chặn, Giới hạn; đổi một ứng dụng qua Cho phép, Giới hạn (nhập số phút), Chặn.
- [ ] **41. Ứng dụng mới cài**
  - Làm: chỉ vào dòng Ứng dụng mới cài và công tắc báo cho phụ huynh.
- [ ] **42. Tên miền**
  - Làm: thêm `example.org`, xóa một tên miền; chuyển sang **Chỉ cho phép** rồi về **Chặn danh sách**.
  - Nói: "Chặn một tên miền là chặn luôn các trang con."
- [ ] **43. Nhóm tên miền**
  - Làm: đổi một nhóm, bấm **Xem các trang**, rồi bấm **Mặc định 6–11 tuổi** để đưa về mặc định.
  - Thấy: 6 nhóm.
- [ ] **44. Ngoại lệ và đường dẫn**
  - Làm: thêm `hoc-tot.example` vào Luôn cho phép; thêm `youtube.com/shorts` vào Đường dẫn bị chặn; lưu.
  - Nói: "Chặn theo đường dẫn chỉ có tác dụng với trang http. Với https, Giờ Xanh không giải mã nên chỉ chặn cả tên miền."

## H. Máy của trẻ (mô phỏng trên web)

- [ ] **45. Biểu tượng khay**
  - Làm: ở `/may-tre`, chỉ vào đồng hồ khay: giờ còn lại, bốn nhóm, sắp tới giờ ngủ, nhiệm vụ.
  - Nói: "Đây là máy trẻ mô phỏng để dễ trình bày. Ứng dụng thật ở phần sau."
- [ ] **46. Xin thêm giờ, rồi hủy**
  - Làm: **Xin thêm giờ**, chọn số phút (có mục Khác), lý do, **Gửi yêu cầu**, **Hủy yêu cầu**.
- [ ] **47. Xin và được duyệt**
  - Làm: gửi lại yêu cầu 15 phút; phụ huynh duyệt.
  - Thấy: máy trẻ hiện "Bố mẹ cho thêm 15 phút".
- [ ] **48. Mở trang bị chặn**
  - Làm: Công cụ demo, **Vào game-online.example**, **Xin phép mở trang**; phụ huynh duyệt ở Yêu cầu.
- [ ] **49. Mở ứng dụng bị chặn**
  - Làm: **Mở Trò chơi A**.
  - Thấy: lý do bị chặn và giờ dùng lại được.
- [ ] **50. Mất mạng**
  - Làm: **Cho máy trẻ ngoại tuyến**; nhìn khay và thẻ Thiết bị trực tuyến; bật lại.
  - Nói: "Mất mạng thì máy vẫn đếm giờ và giữ quy tắc cũ."
- [ ] **51. Nhắc sắp tới giờ**
  - Làm: **Nhảy tới 20:50**.
  - Thấy: thông báo còn 10 phút là tới giờ ngủ.
- [ ] **52. Tới giờ ngủ**
  - Làm: **Nhảy tới 21:05**.
  - Thấy: màn khóa, "Vì sao máy bị khóa?" và nút Màn hình minh bạch.
- [ ] **53. Hết quota**
  - Làm: đặt lại dữ liệu mẫu (đăng nhập lại phụ huynh), rồi **Dùng hết quota hôm nay**.
  - Thấy: "Đã hết giờ hôm nay".
- [ ] **54. Màn hình minh bạch**
  - Làm: mở Màn hình minh bạch, bấm Hôm nay, 7 ngày, 30 ngày.
  - Thấy: cùng số liệu với phụ huynh, và mục **Bố mẹ đã xem dữ liệu của bạn**.
- [ ] **55. Chính sách của trẻ**
  - Làm: bấm **Chính sách**, cuộn qua Bố mẹ thấy gì, Bố mẹ không thấy gì, Quyền của bạn, Bạn muốn dừng?

## I. Báo cáo, nhật ký và chính sách

- [ ] **56. Báo cáo**
  - Làm: 7 ngày, 30 ngày; rê chuột vào một ống; cuộn qua nhóm ứng dụng, ứng dụng, tên miền nhiều nhất.
- [ ] **57. Xuất báo cáo**
  - Làm: **(thử trước)** **Tải CSV** và mở tệp; **In / PDF**.
- [ ] **58. Nhật ký truy cập**
  - Làm: lọc theo người, 7, 30, 90 ngày, sang trang; chỉ vào dòng "Xem báo cáo". Cột IP và giá trị cũ, mới: quay ở máy chủ thật (phần L), bản demo để trống cột IP.
  - Nói: "Bố mẹ xem báo cáo cũng bị ghi lại, và con thấy được."
- [ ] **59. Cài đặt và đồng thuận**
  - Làm: bấm từng mục trong mục lục.
  - Thấy: dữ liệu thu thập và không thu thập, lưu 90 ngày, quyền của trẻ, lịch sử đồng thuận, nút **Thu hồi đồng thuận** và **Gỡ thiết bị**.
- [ ] **60. Xóa toàn bộ dữ liệu**
  - Làm: ở Trẻ em và thiết bị bấm **Xóa toàn bộ dữ liệu** của Bé An, xác nhận.
  - Thấy: tiến trình xóa; Màn hình minh bạch về 0 phút và có dòng báo bố mẹ đã xóa.
  - Lưu ý: quay **sau** các task cần số liệu.

## J. Ba cách dừng, đều minh bạch

Hai nút của trẻ bị ẩn ở máy của An vì dữ liệu mẫu có sẵn yêu cầu thu hồi. Quay ở máy của Minh: ghép nối như task 20 và 22, rồi mở `/may-tre?may=device-minh-pc`, bấm **Chính sách**. Sau mỗi lần gỡ phải đặt lại dữ liệu mẫu và ghép lại.

- [ ] **61. Trẻ tự gỡ**
  - Làm: bấm **Gỡ app**, xác nhận.
  - Nói: "Không cần mật khẩu, không cần chờ. Bố mẹ được báo ngay."
- [ ] **62. Bố mẹ gỡ bằng mật khẩu**
  - Làm: **Bố mẹ gỡ app bằng mật khẩu**; nhập sai một lần, rồi nhập đúng `matkhau123`.
  - Thấy: "Mật khẩu chưa đúng.", rồi "Giờ Xanh đã được gỡ khỏi máy này".
- [ ] **63. Yêu cầu thu hồi**
  - Làm: **Gửi yêu cầu thu hồi** (có ô lời nhắn); phụ huynh bấm **Xác nhận thu hồi**.
  - Thấy: máy trẻ hiện "Đã thu hồi đồng thuận", ngừng ghi ngay.

## K. Dùng trên điện thoại

- [ ] **64. Màn hình hẹp**
  - Làm: thu cửa sổ còn khoảng 390 px (F12, chế độ thiết bị); mở **Menu**, vào Tổng quan và Báo cáo.
  - Lưu ý: nói "dùng được ở cỡ màn hình điện thoại". Nhóm chưa thử trên điện thoại thật.

## L. Máy chủ thật

Dùng cơ sở dữ liệu riêng để không đụng `ogk.db`. Tắt bản demo trước (Ctrl+C). Cửa sổ thứ nhất, chạy lần lượt:

```powershell
cd D:\Projects\manageST_web\server; $env:OGK_DEV_MODE = "1"; $env:OGK_DATABASE_URL = "sqlite:///./quay-video.db"
```

```powershell
.venv\Scripts\python.exe -m ogk_server.seed
```

```powershell
.venv\Scripts\python.exe -m uvicorn ogk_server.main:create_app --factory --port 8000
```

Cửa sổ thứ hai:

```powershell
cd D:\Projects\manageST_web\web; npm run dev:api
```

Tất cả task ở phần này là **(thử trước)**.

- [ ] **65. Đăng ký tài khoản thật**
  - Làm: đăng ký một tài khoản thử (dùng số điện thoại giả), đăng nhập.
- [ ] **66. Tài khoản và bảo mật**
  - Làm: mở mục **Tài khoản và bảo mật**.
  - Thấy: thông tin đăng nhập, xác thực hai bước, xóa tài khoản.
- [ ] **67. Bật xác thực hai bước**
  - Làm: bật, quét mã QR bằng ứng dụng xác thực, nhập mã 6 số; lưu mã dự phòng (Chép tất cả, Tải về).
  - Lưu ý: **che mã QR và mã dự phòng**, hoặc xóa tài khoản này sau khi quay.
- [ ] **68. Đăng nhập hai bước**
  - Làm: đăng xuất, đăng nhập bằng mã 6 số; lần sau bằng một mã dự phòng. Chỉ nút tạo mã dự phòng mới và nút tắt.
- [ ] **69. Khóa khi sai nhiều lần**
  - Làm: nhập sai mật khẩu 5 lần.
  - Thấy: thông báo bị khóa tạm. Dùng tài khoản phụ vì phải chờ 15 phút mới vào lại được.
- [ ] **70. Lệnh tới ngay**
  - Làm: ghép nối máy trẻ ở tab thứ hai, xin thêm giờ, phụ huynh duyệt.
  - Nói: "Máy chủ rung chuông qua WebSocket nên máy con nhận gần như ngay."
- [ ] **71. Quản trị viên**
  - Làm: cấp quyền bằng `.venv\Scripts\python.exe -m ogk_server.routers.admin an.me`, rồi gọi `GET /admin/accounts` ở `http://127.0.0.1:8000/docs`.
  - Nói: "Quản trị viên chỉ thấy số trẻ và số máy, không thấy dữ liệu của trẻ."
- [ ] **72. Xóa tài khoản vĩnh viễn**
  - Làm: xóa tài khoản thử vừa tạo ở task 65.

## M. Ứng dụng thật trên máy Windows

Giữ máy chủ ở phần L. Lấy mã ghép nối từ web. Mỗi lệnh chạy trong thư mục `agent`. Tất cả là **(thử trước)**.

- [ ] **73. Ghép nối bằng dòng lệnh**
  - Làm: chạy lệnh dưới, nhập mã, đọc nội dung, gõ "đồng ý".

```powershell
cd D:\Projects\manageST_web\agent; .venv\Scripts\python.exe -m ogk_agent pair --server http://127.0.0.1:8000
```

- [ ] **74. Chạy agent và biểu tượng khay**
  - Làm: chạy `run --enforce --heartbeat 5` ở một cửa sổ và `tray` ở cửa sổ khác.
  - Thấy: biểu tượng đồng hồ. Bấm phải có bốn mục, **không có nút Thoát hay ẩn**.
- [ ] **75. Bốn cửa sổ của trẻ**
  - Làm: mở Xem giờ còn lại, Xin thêm giờ, Màn hình minh bạch, Cài đặt và đồng thuận.
- [ ] **76. Đếm giờ thật**
  - Làm: dùng một ứng dụng vài phút, xem số phút tăng trên web; chạy `status`.
  - Nói: "Khóa máy hoặc rời máy quá 5 phút thì không tính giờ. Nhóm đo một giờ liên tục, lệch 0,2 giây."
- [ ] **77. Chặn ứng dụng thật**
  - Làm: đặt quy tắc chặn Notepad trên web, mở Notepad.
  - Thấy: Notepad bị đóng, cửa sổ nói rõ lý do.
- [ ] **78. Khóa máy từ xa**
  - Làm: lưu hết việc, bấm **Khóa ngay** trên web. **Quay màn hình này bằng điện thoại.**
  - Thấy: Windows về màn hình khóa.
- [ ] **79. Cảnh báo và khóa khi hết giờ (chưa kiểm chứng)**
  - Làm: đặt quota thấp, chờ nhắc 10, 5, 1 phút và 60 giây để lưu bài.
- [ ] **80. Nhắc nghỉ mắt 20-20-20**
  - Làm: dùng máy liên tục 20 phút, quay lúc thông báo hiện, cắt bớt đoạn chờ.
- [ ] **81. Chỉnh đồng hồ**
  - Làm: lùi giờ Windows vài phút khi agent đang chạy, rồi chỉnh lại.
  - Thấy: "Giờ máy bị đổi" trong nhật ký, ở cả hai bên.
- [ ] **82. Mất mạng rồi có lại**
  - Làm: tắt máy chủ một lúc, chạy lại.
  - Nói: "Nhóm từng tắt Wi-Fi mười phút, máy chủ nhận đủ 600 giây, không mất và không trùng."
- [ ] **83. Dịch vụ Windows và DNS**
  - Làm: dùng máy đã cài dịch vụ theo `agent/README.md`. Chạy `sc.exe query GioXanhAgent` và `nslookup example.org.` khi tên này bị chặn.
  - Thấy: RUNNING; Non-existent domain.
  - Lưu ý: ngày 28/12/2026 máy phát triển **chưa cài** dịch vụ. Nếu không cài lại, chiếu ảnh và số liệu trong `docs/ky-thuat-mang/ket-qua-chan-dns.md`, nói rõ là kết quả đã đo.
- [ ] **84. SafeSearch, chặn DoH, chặn đi vòng**
  - Làm: tìm bằng Bing; chạy `nslookup example.org. 8.8.8.8`.
  - Thấy: SafeSearch ở mức nghiêm ngặt; hỏi thẳng 8.8.8.8 thì hết thời gian chờ. Cần dịch vụ như task 83.
- [ ] **85. Chặn theo đường dẫn**
  - Làm: chạy agent với `--http-proxy`, đặt proxy của trình duyệt là `127.0.0.1:8899`, mở một trang http:// có đường dẫn bị chặn.
- [ ] **86. Tự phục hồi**
  - Làm: chiếu kết quả đo: dịch vụ bị kết thúc thì chạy lại sau khoảng 5 giây.
- [ ] **87. Hai máy của một trẻ**
  - Làm: chiếu kết quả T11 trong `docs/ra-soat/06-kiem-thu-hai-may.md`.
  - Nói: "Con dùng hai máy thì quota tính chung."
- [ ] **88. Trẻ gỡ app thật**
  - Làm: Cài đặt và đồng thuận, **gỡ Giờ Xanh**.
  - Thấy: "Đã gỡ Giờ Xanh. Toàn bộ dữ liệu của nó trên máy này đã được xóa."

## N. Bảo mật, kiểm thử và kết thúc

- [ ] **89. Bảo mật**
  - Làm: chiếu Bảng 7 trong báo cáo.
  - Nói: "Mật khẩu được băm, dữ liệu nhạy cảm được mã hóa, chính sách có chữ ký HMAC, máy con ghim chứng chỉ của máy chủ. Agent dừng nếu biểu tượng khay không chạy. Mất kết nối quá 7 ngày thì chỉ nhắc, không khóa. Dữ liệu tự xóa sau 90 ngày."
- [ ] **90. Kiểm thử**
  - Làm: chạy test hoặc chiếu Bảng 9.
  - Nói: "894 test đều đạt: web 229, máy chủ 227, agent 438."
- [ ] **91. Nhật ký sử dụng AI**
  - Làm: mở `docs/AI_USAGE.md`, mục 7.
  - Nói: AI làm phần nào, nhóm quyết định và kiểm tra phần nào. Nói đúng thực tế của nhóm.
- [ ] **92. Hạn chế**
  - Nói: "VPN vượt được bộ lọc tên miền. Google và SMS mới là mô phỏng. Nhóm chưa thử trên máy thật việc khóa khi hết quota, khởi động từ USB và gỡ dịch vụ." Bỏ mục nào nhóm đã thử được.
- [ ] **93. Lời kết (có hình sinh viên)**
  - Làm: từng thành viên nói phần mình phụ trách và cảm ơn thầy.

## Đăng YouTube và nộp

- [ ] **94** Xem lại cả video: nghe rõ, không lộ mật khẩu, mã QR, email hay số điện thoại thật.
- [ ] **95** Tải lên YouTube, chọn **Không công khai** (ai có link đều xem được) hoặc **Công khai**. Không chọn **Riêng tư**.
- [ ] **96** Đặt tên: "Giờ Xanh: ứng dụng hỗ trợ quản lý việc sử dụng máy tính của trẻ em". Ghi mốc thời gian các phần A đến N ở mô tả.
- [ ] **97** Mở link bằng cửa sổ ẩn danh để chắc thầy xem được.
- [ ] **98** Dán link vào chỗ `[Dán link YouTube]` ở bìa `docs/BaoCao.docx`, lưu, rồi dựng lại bản nộp.

## Nếu cần rút ngắn

Giữ các task 1, 2, 12, 15, 20 đến 24, 30, 31, 33, 36, 40, 42, 43, 47 đến 49, 51 đến 54, 56, 58, 60 đến 62, 74, 77, 78, 90, 92, 93, 98. Các task còn lại nói lướt hoặc để ở mô tả video.
