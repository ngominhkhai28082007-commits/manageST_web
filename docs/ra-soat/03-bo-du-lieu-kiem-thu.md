# Bộ dữ liệu kiểm thử và bộ test tự động

> Rà soát ngày 2026-11-16. Dữ liệu nằm ở `docs/du-lieu-kiem-thu/`. Nhật ký chạy test nằm ở `docs/ket-qua-test/`.
> Đợt rà soát đầu (16/11) **không sửa mã**; phần "chạy thử" dùng script tạm ngoài kho và chỉ đọc mã. **Cập nhật 17/11:** sau hỏi-đáp Quy định 3, hàm `isDomainBlocked` đã được sửa; mục 4 ghi cả kết quả trước và sau khi sửa.

## 1. Đề gợi ý gì

Phụ lục của đề gợi ý **60 tên miền** chia sáu nhóm; mục F2 đặt hai tiêu chí nghiệm thu cho bộ lọc website; "Quy định về dữ liệu kiểm thử" cấm tên miền nội dung người lớn.

| Nhóm gợi ý | Số lượng | Dùng để kiểm tra |
|---|---|---|
| Giáo dục | 20 | Dương tính giả (không được chặn nhầm) |
| Giải trí phù hợp lứa tuổi | 10 | Chính sách theo nhóm |
| Mạng xã hội | 8 | Chính sách mặc định cho trẻ 6–11 tuổi |
| Trò chơi trực tuyến | 7 | Ngân sách thời gian theo nhóm ứng dụng |
| Điểm cuối DoH | 5 | Phát hiện và xử lý DNS-over-HTTPS |
| Tên miền mô phỏng cần chặn | 10 | Chặn đúng; chỉ dùng miền trung tính hoặc miền tự đăng ký |

Tiêu chí F2: **chặn ≥ 95% trong bộ 50 tên miền kiểm thử; 0 dương tính giả trên 20 tên miền giáo dục**; bảng phân loại nộp kèm **tối thiểu 200 mục**.

## 2. Cách đọc con số "50"

Đề ghi "bộ 50 tên miền" nhưng phụ lục cộng lại là 60. Nên **hỏi thầy cho chắc**. Trong lúc chờ, bộ dữ liệu được thiết kế để thỏa **cả hai cách đọc**:

- **Cách đọc A (mình chọn):** 50 = 30 tên miền cần chặn (mạng xã hội 8 + trò chơi 7 + DoH 5 + mô phỏng 10) + 20 tên miền giáo dục. "Chặn ≥ 95%" tính trên 30 tên miền cần chặn; "0 dương tính giả" tính trên 20 tên miền giáo dục.
- **Cách đọc B:** 50 tên miền **đều cần chặn**. Bộ dữ liệu có đúng **50 truy vấn cần chặn** (30 tên miền gốc + 20 tên miền con), nên cũng đủ.

Nhóm "giải trí phù hợp lứa tuổi" (10) mặc định **cho phép**: DNS chỉ chặn hoặc cho, không đếm được ngân sách thời gian; phần ngân sách là việc của bộ đếm ứng dụng (F1.6).

## 3. Bộ dữ liệu đã soạn

| File | Nội dung | Số dòng |
|---|---|---|
| `ten-mien-kiem-thu.csv` | **90 truy vấn** gồm 60 tên miền gợi ý của đề, 20 tên miền con của các miền cần chặn, 10 "bẫy giống tên" | 90 (cần chặn 50, cần cho phép 40) |
| `ca-bien-so-khop.csv` | 14 ca biên khi so khớp tên miền (chữ hoa, dấu chấm cuối, nhiều cấp con, punycode, nhãn 63 ký tự...) | 14 |
| `doh-diem-cuoi.csv` | 5 điểm cuối DoH công khai và tên miền canary của Firefox | 6 |
| `phan-loai-ten-mien.csv` | **Bảng phân loại 211 mục** theo đúng 6 nhóm của đề, kèm hành động mặc định cho trẻ 6–11 tuổi | 211 |

Bảng phân loại theo nhóm: giáo dục 65, giải trí 32, mạng xã hội 26, trò chơi 32, không phù hợp lứa tuổi 25, chưa phân loại 31 (tổng 211, đạt yêu cầu ≥ 200). Cột `mac_dinh_tre_6_11` nhận một trong `cho_phep`, `cho_phep_co_ngan_sach`, `chan`, `cho_phep_bao_phu_huynh`.

Lưu ý về nhóm "không phù hợp lứa tuổi": theo quy định của đề, **không đưa tên miền nội dung người lớn vào dữ liệu**. Vì vậy 25 mục của nhóm này là **tên miền dự phòng** dạng `nhom5-mau-01.example`. Hạ tầng phân loại vẫn chứng minh được; danh sách thật nên nạp từ nguồn công khai bên ngoài khi chạy thật, không đính kèm vào bài nộp.

Mọi tên miền thật trong bộ dữ liệu là trang phổ thông, công khai (trường học, thư viện, từ điển, báo điện tử, mạng xã hội, trò chơi). Tên miền mô phỏng dùng `.example` theo RFC 2606.

## 4. Kết quả chạy thử trên mã của web (16/11 trước khi sửa, chạy lại 17/11 sau khi sửa)

Hiện **không có DNS proxy**, nên chưa chạy được bộ dữ liệu qua `127.0.0.1:53`. Để vẫn có số liệu thật, mình chạy bộ dữ liệu qua hàm đối chiếu tên miền duy nhất của dự án (`isDomainBlocked` trong `web/src/data/selectors.ts`, dùng cho mô phỏng chặn website) và so với hai cách so khớp tham chiếu. Danh sách chặn là 30 tên miền gốc cần chặn.

| Cách so khớp | Chặn đúng (50 cần chặn) | Tên miền gốc | Tên miền con | Dương tính giả (40 cần cho) | Giáo dục |
|---|---|---|---|---|---|
| Hàm của web **trước khi sửa** (so khớp chính xác; chạy 16/11) | 30/50 = 60% | 30/30 | 0/20 | 0/40 | 0/20 |
| **Hàm của web sau khi sửa** (khớp theo ranh giới nhãn; chạy lại 17/11) | **50/50 = 100%** | 30/30 | 20/20 | 0/40 | 0/20 |
| **DNS proxy của agent** (`domain_filter.is_blocked`, chạy 21/11 bằng test `test_the_assignments_domain_set_is_blocked_fully_with_no_false_positive`) | **50/50 = 100%** | 30/30 | 20/20 | 0/40 | 0/20 |
| Tham chiếu đúng (khớp theo ranh giới nhãn) | 50/50 = 100% | 30/30 | 20/20 | 0/40 | 0/20 |
| `endsWith` không có dấu chấm (lỗi hay gặp) | 50/50 = 100% | 30/30 | 20/20 | **3/40** (`box.com`, `dropbox.com`, `notpoki.com`) | 0/20 |

Kết luận:

- **Trước khi sửa**, hàm của web **không đạt tiêu chí "chặn ≥ 95%"** nếu tính cả tên miền con, vì nó chỉ so khớp **chính xác**: danh sách có `facebook.com` thì `www.facebook.com` vẫn qua, trong khi đề yêu cầu "chặn theo tên miền và **toàn bộ tên miền con**". **Đã sửa ngày 17/11/2026** (`selectors.ts`: `isSameOrSubdomain`, chuẩn hóa bằng `normalizeDomain`) và chạy lại: **50/50 = 100%, 0/40 chặn nhầm**; test ở `selectors.test.ts`. **Từ 21/11/2026 DNS proxy của agent dùng cùng thuật toán** và cũng đạt 50/50, 0/40 trên chính bộ này, cùng mọi ca biên của `ca-bien-so-khop.csv` (test `test_the_matching_edge_cases_behave_like_the_web`); `nslookup www.game-online.example 127.0.0.1` qua proxy trả `Non-existent domain`.
- Cách so khớp theo ranh giới nhãn đạt 100% và 0 dương tính giả. Cách `endsWith` thiếu dấu chấm chặn nhầm `box.com` khi danh sách có `x.com`: 10 "bẫy giống tên" trong bộ dữ liệu có đúng để bắt lỗi này.
- Ca biên: **trước khi sửa**, hàm không xử lý **dấu chấm cuối** (`facebook.com.` là dạng tên miền tuyệt đối mà trình phân giải vẫn gửi) và **nhiều cấp tên miền con**. Sau khi sửa, 13 ca biên áp dụng được cho `facebook.com` (bỏ ca canary DoH, thuộc về DNS proxy) đều cho kết quả đúng như mong đợi.

Cách so khớp tham chiếu (đã có trong web ở `isSameOrSubdomain`; DNS proxy của agent sẽ dùng cùng thuật toán khi làm):

```text
chuẩn hóa: cắt khoảng trắng, đổi chữ thường, bỏ dấu chấm cuối
bị chặn nếu tồn tại mục e trong danh sách sao cho: tên == e  HOẶC  tên kết thúc bằng "." + e
```

## 5. Kiểm thêm khi có DNS proxy (đề xuất)

Khi làm lát 5, nên chạy **tự động** các nhóm kiểm tra sau; mỗi nhóm đều có dữ liệu sẵn hoặc ghi rõ cách tạo.

| Nhóm | Kiểm tra | Dữ liệu |
|---|---|---|
| Đúng sai | 50 truy vấn cần chặn đều bị chặn; 40 truy vấn cần cho đều qua | `ten-mien-kiem-thu.csv` |
| So khớp | Chữ hoa, dấu chấm cuối, nhiều cấp con, bẫy giống tên | `ca-bien-so-khop.csv` |
| Loại bản ghi | Truy vấn `A`, `AAAA` và `HTTPS` (loại 65) cho cùng tên miền bị chặn đều bị chặn; nếu chỉ chặn `A` thì trình duyệt dùng `AAAA` hoặc `HTTPS` để lách | Dùng 5 tên miền gốc bất kỳ |
| Cách trả lời chặn | `NXDOMAIN` hay địa chỉ "hố đen" `0.0.0.0` và `::`; trình duyệt hiện lỗi gì; có để lộ lý do cho trẻ không | Một tên miền bị chặn |
| CNAME | Tên miền cho phép nhưng CNAME sang tên miền bị chặn thì xử lý ra sao (nên chặn theo cả chuỗi) | Tự dựng bằng máy chủ DNS giả |
| UDP và TCP | Phản hồi lớn hơn 512 byte hoặc cờ cắt (TC) thì máy khách thử lại bằng TCP cổng 53; proxy phải trả lời cả hai | Truy vấn có nhiều bản ghi |
| Bộ đệm | Hết hạn TTL thì hỏi lại; đổi chính sách thì bộ đệm không còn trả kết quả cũ | Đổi danh sách giữa hai lần hỏi |
| Mất đường lên | Máy chủ DNS thượng nguồn không trả lời: có hết giờ hợp lý, tên miền không bị chặn có bị treo | Tắt máy chủ DNS giả |
| SafeSearch | `www.google.com` trả về CNAME sang `forcesafesearch.google.com`; kiểm bằng `nslookup` và trình duyệt | `nslookup www.google.com 127.0.0.1` |
| DoH | Điểm cuối DoH bị chặn; `use-application-dns.net` trả `NXDOMAIN`; bật DoH trong Chrome rồi ghi kết quả | `doh-diem-cuoi.csv` |
| DNS thủ công | Đặt DNS card mạng thành `8.8.8.8` rồi mở tên miền bị chặn; quy tắc tường lửa chặn cổng 53 tới địa chỉ khác `127.0.0.1` có hiệu lực không | Máy thử, quyền quản trị |
| Hiệu năng | Độ trễ phân giải p50 và p95, mỗi phép ≥ 30 mẫu, có và không có proxy | Xem báo cáo kỹ thuật mạng, M4 |

**Nên dùng máy chủ DNS thượng nguồn giả** (một ổ UDP cục bộ trả về một địa chỉ cố định cho mọi tên): khi đó "được phép" nghĩa là nhận lại địa chỉ cố định, "bị chặn" nghĩa là nhận `NXDOMAIN` hoặc `0.0.0.0`, phân biệt được rõ. Nếu dùng DNS thật, tên miền `.example` và các tên miền con không tồn tại đều trả `NXDOMAIN`, nên không phân biệt được "bị chặn" với "không tồn tại".

## 6. Bộ test tự động: đã đủ chưa

Yêu cầu nộp: **tối thiểu 15 unit test và 5 kịch bản tích hợp, kèm ảnh chụp kết quả chạy**.

| Bộ | Số test | Loại chính | Chạy bằng |
|---|---|---|---|
| Web (`web/src/**/*.test.ts`) | 204 | Đơn vị: reducer, selector, lịch, kiểm tra dữ liệu, biểu đồ, đổi hành động thành lệnh gọi API, lưu `localStorage` | `npm test` |
| Server (`server/tests`) | 186 | Tích hợp mức API (`TestClient`, SQLite trong bộ nhớ, đồng hồ giả): đăng nhập, ghép nối, chính sách, lệnh, yêu cầu, báo cáo, WebSocket, xóa dữ liệu, dọn 90 ngày | `pytest` |
| Agent (`agent/tests`) | 400 | Đơn vị: luật quyết định, bộ đếm giờ, sổ tay, cổng nội bộ, Tray, chặn thật, dịch vụ, DNS proxy, proxy HTTP; **22 kịch bản e2e** chạy agent thật với server thật qua mạng (`test_e2e.py`) | `pytest` |
| **Tổng** | **798** | | |

**Đã vượt xa** ngưỡng 15 unit test và 5 kịch bản tích hợp. Năm kịch bản tích hợp tiêu biểu nên nêu trong báo cáo:

1. Ghép nối, rồi lần đồng bộ đầu tiên tải chính sách của phụ huynh (`test_pairing_then_first_sync_downloads_the_parents_policy`).
2. Số phút lên dashboard và **không bao giờ đếm hai lần** dù gửi lại (`test_minutes_reach_the_parents_dashboard_and_are_never_counted_twice`).
3. Phụ huynh đổi chính sách, tới agent qua chuông WebSocket (`test_parent_edits_reach_the_agent_through_the_bell`).
4. "Xóa toàn bộ dữ liệu" thắng cả những phút đang chờ gửi (`test_deleting_all_data_beats_minutes_that_were_still_waiting_to_be_sent`).
5. Thu hồi đồng thuận: agent ngừng và quên mọi thứ (`test_after_the_parent_confirms_revoking_the_agent_stops_and_forgets`).

Còn thiếu so với đề:

- **Thư mục `/tests` ở gốc kho**: test hiện nằm cạnh từng phần (`web/`, `server/tests`, `agent/tests`). Cách rẻ nhất là ghi rõ tương ứng trong báo cáo và README; hoặc thêm `tests/README.md` chỉ đường.
- **Ảnh chụp kết quả chạy:** đã lưu **nhật ký chạy thật** (`docs/ket-qua-test/web.txt`, `server.txt`, `agent.txt`, kèm ngày giờ, nhánh, commit). Bài nộp cần **ảnh chụp màn hình thật**: mở ba cửa sổ dòng lệnh, chạy ba lệnh ở mục "Cách chạy lại" của `01-doi-chieu-yeu-cau.md`, chụp mỗi cửa sổ khi dòng tổng kết `passed` hiện ra.
- **Chưa có test cho** những gì chưa làm: chặn thật, DNS proxy, chống chỉnh đồng hồ, ký HMAC chính sách. Khi làm các phần đó, thêm test cùng lúc, và thêm test chạy bộ dữ liệu ở mục 3 (cần hỏi-đáp Quy định 3 trước).

Hai điều nên biết khi chạy test: một cảnh báo `PytestUnraisableExceptionWarning` của tkinter lúc dọn dẹp bài `test_an_unreachable_agent_is_explained_not_hidden` của Tray (vô hại, không làm test hỏng); và pytest in thêm cảnh báo `StarletteDeprecationWarning` về `httpx` khi chạy test server.
