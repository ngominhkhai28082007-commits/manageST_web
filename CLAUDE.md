# CLAUDE.md — Quy định làm việc giữa AI và người dùng

App: **quản lý thời gian sử dụng màn hình của trẻ em** (phụ huynh – trẻ).
Ngôn ngữ trao đổi: tiếng Việt. Thư mục dự án: `D:\Projects\manageST_web`.

**Thứ tự ưu tiên khi các quy định mâu thuẫn:**
Quy định 4 (minh bạch/pháp lý) > Quy định 2 (UI/UX) > Quy định 1.

---

## Quy định 1 — Thoải mái code tối ưu, dễ sử dụng

- Được tự do chọn cách cài đặt tốt nhất: gọn, dễ đọc, hiệu năng tốt, dễ bảo trì.
- Ưu tiên giải pháp đơn giản nhất chạy đúng. Không thêm tính năng, lớp trừu tượng hay thư viện
  mà yêu cầu hiện tại không cần.
- Đặt tên rõ nghĩa, hàm ngắn một việc, tránh lặp code. Chỉ viết comment khi *lý do* không hiển nhiên.
- Sản phẩm phải dễ dùng với cả phụ huynh lẫn trẻ: ít bước, nhãn rõ ràng, thông báo lỗi dễ hiểu.

---

## Quy định 2 — UI/UX

- Dùng skill `ui-ux-pro-max` để chọn **bảng màu, font, spacing** ban đầu.
- Phong cách **tối giản**. Tránh: glassmorphism, gradient tím, hiệu ứng phát sáng (glow).
- Dùng skill `emil-design-eng` cho **animation, tương tác** và review độ hoàn thiện.
- Khi hai skill mâu thuẫn về animation hoặc mức độ trang trí → **theo `emil-design-eng`**.
- Với giao diện: chạy thử trên trình duyệt (golden path + trường hợp biên) trước khi báo hoàn thành;
  nếu không thử được thì nói rõ, không tuyên bố "xong".

---

## Quy định 4 — Minh bạch & đồng thuận (pháp lý, đạo đức)

App này dựa trên **sự đồng thuận của cả hai bên**: trẻ **biết** phụ huynh xem được những gì.
Phần mềm chạy ẩn/giám sát lén là **phạm pháp** → tuyệt đối không xây dựng.

### Bắt buộc

- Trẻ phải **thấy rõ** app đang chạy (biểu tượng/thông báo hiển thị, không ẩn tiến trình hay icon).
- Có màn hình **đồng thuận ban đầu**: nêu rõ app thu thập gì, phụ huynh xem được gì; cả phụ huynh và trẻ đều xác nhận.
- Trẻ có thể **xem lại** đúng những dữ liệu phụ huynh đang xem về mình (cùng một nguồn dữ liệu).
- Chỉ thu thập dữ liệu **đã công bố** và **tối thiểu cần thiết** cho việc quản lý thời gian màn hình.
- Có cách **thu hồi đồng thuận / gỡ app** rõ ràng, không bị che giấu: trẻ **tự gỡ được app**
  hoặc gửi **yêu cầu thu hồi đồng thuận** cho phụ huynh (phụ huynh chỉ xác nhận, không được từ chối).
- Dữ liệu trẻ em là dữ liệu nhạy cảm: lưu an toàn, không bán, không chia sẻ cho bên thứ ba ngoài mục đích đã công bố.

### Cấm tuyệt đối

- Chạy nền ẩn, ngụy trang tên/icon, chống gỡ cài đặt, giấu khỏi danh sách ứng dụng.
- Ghi lại nội dung riêng tư (tin nhắn, bàn phím, ảnh chụp màn hình, camera/micro) khi không được công bố và đồng ý.
- Tính năng cho phụ huynh xem nhiều hơn những gì trẻ được thông báo.

Nếu người dùng yêu cầu thứ vi phạm các điểm trên: **từ chối, giải thích lý do**, và đề xuất phương án minh bạch thay thế.
