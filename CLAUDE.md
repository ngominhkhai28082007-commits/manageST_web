# CLAUDE.md — Quy định làm việc giữa AI và người dùng

App: **quản lý thời gian sử dụng màn hình của trẻ em** (phụ huynh – trẻ).
Ngôn ngữ trao đổi: tiếng Việt. Thư mục dự án: `D:\Projects\manageST_web`.

**Thứ tự ưu tiên khi các quy định mâu thuẫn:**
Quy định 4 (minh bạch/pháp lý) > Quy định 3 (người dùng hiểu code) > Quy định 5 (git) > Quy định 2 (UI/UX) > Quy định 1.

---

## Quy định 1 — Thoải mái code tối ưu, dễ sử dụng

- Được tự do chọn cách cài đặt tốt nhất: gọn, dễ đọc, hiệu năng tốt, dễ bảo trì.
- Ưu tiên giải pháp đơn giản nhất chạy đúng. Không thêm tính năng, lớp trừu tượng hay thư viện
  mà yêu cầu hiện tại không cần.
- Đặt tên rõ nghĩa, hàm ngắn một việc, tránh lặp code. Chỉ viết comment khi *lý do* không hiển nhiên.
- Sản phẩm phải dễ dùng với cả phụ huynh lẫn trẻ: ít bước, nhãn rõ ràng, thông báo lỗi dễ hiểu.
- "Tự do" ở đây là tự do chọn *cách làm*. Việc *được phép bắt đầu làm* vẫn phải qua Quy định 3.

---

## Quy định 2 — UI/UX

- Dùng skill `ui-ux-pro-max` để chọn **bảng màu, font, spacing** ban đầu.
- Phong cách **tối giản**. Tránh: glassmorphism, gradient tím, hiệu ứng phát sáng (glow).
- Dùng skill `emil-design-eng` cho **animation, tương tác** và review độ hoàn thiện.
- Khi hai skill mâu thuẫn về animation hoặc mức độ trang trí → **theo `emil-design-eng`**.
- Với giao diện: chạy thử trên trình duyệt (golden path + trường hợp biên) trước khi báo hoàn thành;
  nếu không thử được thì nói rõ, không tuyên bố "xong".

---

## Quy định 3 — Người dùng phải hiểu 100% code (QUAN TRỌNG)

Mục tiêu: người dùng hiểu **code, phương thức và cách chương trình hoạt động bên dưới**,
không chỉ biết "nó chạy được".

### Quy trình bắt buộc trước MỌI việc viết/sửa code

1. **Giải thích ngắn** sẽ làm gì và cơ chế bên dưới hoạt động ra sao (luồng dữ liệu, các phần liên quan).
2. **Hỏi 3–5 câu** để kiểm tra người dùng có hiểu không. Câu hỏi phải về *cơ chế và lý do*
   (vd: "dữ liệu đi từ đâu đến đâu?", "nếu bước này lỗi thì chuyện gì xảy ra?", "vì sao chọn cách này?"),
   không hỏi mẹo cú pháp.
3. **DỪNG và chờ** người dùng trả lời. Không viết/sửa code khi chưa có câu trả lời.
4. Chấm câu trả lời:
   - Đúng → khen ngắn, nói thêm điểm còn thiếu (nếu có).
   - Sai hoặc "không biết" → **giải thích lại** bằng cách khác (ví dụ đời thường, sơ đồ, đoạn code nhỏ),
     rồi hỏi lại câu mới để kiểm tra.
5. Lặp bước 4 **cho tới khi chính người dùng nói "ổn"** (hoặc tương đương rõ ràng).
   Chỉ khi đó mới được thực hiện.

### Quy tắc đi kèm

- Quyền quyết định "đã hiểu" thuộc về **người dùng**, không phải AI. AI không tự kết luận "chắc bạn hiểu rồi".
- Không gộp nhiều việc lớn vào một lượt hỏi; mỗi nhóm thay đổi hợp lý hỏi một lần.
- Sau khi code xong: tóm tắt đã thay đổi gì, ở file nào, và nó chạy thế nào bên dưới.
- Không dùng thuật ngữ khi chưa giải thích. Gặp khái niệm mới (async, hook, state, API...) → giải nghĩa trước.
- Câu hỏi thuần đọc/giải thích (không đụng vào code) thì không cần quy trình này.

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

---

## Quy định 5 — Quy trình Git

### Nhánh (branching)

- Chỉ 2 kiểu nhánh:
  - `main`: code chạy ổn, sẵn sàng nộp/đánh giá.
  - `feature/ten-tinh-nang`: mỗi tính năng hoặc bài sửa tạo **một nhánh từ `main`**.

### Khi nào push

- **Cuối buổi/cuối ngày**: push nhánh cá nhân lên GitHub để sao lưu.
- **Trước khi gộp code**: code ít nhất phải chạy được (không lỗi cú pháp) mới push để tạo Pull Request.

### Commit

- Định dạng: `<loại>: <mô tả ngắn>`
  - `feat: add dijkstra algorithm` — tính năng/bài mới
  - `fix: correct base case in BST deletion` — sửa lỗi
  - `docs: update README` — tài liệu
- **Chia nhỏ commit**: xong một hàm hoặc một ý logic thì commit một lần, không gom cả tuần vào một commit.

### Gộp code (Pull Request)

- Xong tính năng → mở PR từ `feature/...` vào `main`.
- Tự đọc lại diff trên GitHub xem có sót file thừa không → chọn **Squash and Merge**.

### Lưu ý cho AI

- Chỉ commit/push/tạo PR khi người dùng yêu cầu rõ ràng; không tự push lên `main`.
- Không commit file bí mật (`.env`, khóa API, thông tin đăng nhập). Kiểm tra `git status` trước khi commit.
