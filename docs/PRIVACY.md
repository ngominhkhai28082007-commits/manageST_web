# PRIVACY: dữ liệu nào, để làm gì, giữ bao lâu, ai xem được

> Tài liệu dữ liệu của **Giờ Xanh** (OpenGuard Kids: OGK-Agent, OGK-Server và web). Soạn ngày 2026-11-17 từ mã trong kho
> (`server/ogk_server/models.py`, `schemas.py`, `agent/ogk_agent/store.py`, `web/src/content/policy.ts`).
> Khớp với Chính sách **bản 1.2** (cập nhật 21/11/2026) mà app đang cho hai bên đọc.
> **Nhóm đã đọc và duyệt ngày 27/11/2026.** Còn một chỗ nhóm phải điền: email liên hệ ở cuối mục 7. Chỗ nào lời công bố chưa khớp với mã thì ghi ở mục 6.
> Mục 7 là **bản dành cho trẻ đọc**, viết bằng lời đơn giản.

## 1. Phạm vi sử dụng hợp pháp

Giờ Xanh là công cụ **đồng hành**, không phải phần mềm theo dõi lén.

**Dùng để:** phụ huynh hoặc người giám hộ hợp pháp cùng trẻ quản lý thời gian dùng **máy tính Windows của trẻ**, với sự **biết và đồng ý của cả hai bên**.

**Không dùng để:**

- theo dõi người lớn (vợ, chồng, người yêu, đồng nghiệp...) hoặc bất kỳ ai không phải trẻ do mình giám hộ;
- chạy ngầm, giấu biểu tượng, ngụy trang tên hay chống gỡ cài đặt;
- ghi lại nội dung riêng tư: tin nhắn, phím gõ, ảnh chụp màn hình, camera, micro.

Những điều app bảo đảm bằng thiết kế (có test đi kèm, xem `docs/ra-soat/01-doi-chieu-yeu-cau.md`):

1. **Hai bên cùng đồng ý** ở bước ghép nối. Trẻ không đồng ý thì máy không được kích hoạt và không có token nào được cấp.
2. **Trẻ luôn thấy** biểu tượng đồng hồ ở khay hệ thống. Không có nút ẩn hay thoát.
3. **Trẻ xem được đúng dữ liệu phụ huynh xem** (cùng một nguồn dữ liệu), kể cả những lần phụ huynh đã mở báo cáo.
4. **Thu hồi và gỡ bất cứ lúc nào:** trẻ gửi yêu cầu thu hồi (phụ huynh chỉ có nút xác nhận, không từ chối được) hoặc tự gỡ app; sau đó máy ngừng ghi ngay.
5. **Chỉ thu dữ liệu tối thiểu** và đã công bố ở mục 2; máy chủ từ chối mọi trường dữ liệu lạ.
6. **Không bán, không chia sẻ** cho bên thứ ba.

**Cơ sở pháp lý tham chiếu.** Đề bài nêu Nghị định 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân. Từ 01/01/2026 còn có Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. Nhóm bám các nguyên tắc chung của hai văn bản: có sự đồng ý của người đại diện hợp pháp và của trẻ, nêu rõ mục đích, thu thập tối thiểu, quyền rút lại đồng ý và quyền xóa. **Nhóm chưa đối chiếu từng điều khoản**; cần kiểm tra thêm văn bản hướng dẫn đang còn hiệu lực trước khi khẳng định tuân thủ.

## 2. Bảng dữ liệu: trường dữ liệu, mục đích, thời hạn, người xem

"Phụ huynh" là tài khoản sở hữu trẻ đó. "Trẻ" xem qua Màn hình minh bạch và màn Chính sách trên máy của mình.

### A. Tài khoản phụ huynh

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Tên đăng nhập | Server, bảng `accounts` | Đăng nhập | Đến khi phụ huynh xóa tài khoản (nút "Xóa tài khoản" ở màn Tài khoản và bảo mật, xóa luôn dữ liệu của các con; từ 27/11/2026) | Chính phụ huynh |
| Số điện thoại | Server, `accounts` | Đăng nhập; nhận mã xác minh khi quên mật khẩu | Như trên | Chính phụ huynh |
| Bản băm mật khẩu (scrypt, có muối) | Server, `accounts` | Xác thực. Mật khẩu gốc **không lưu** | Như trên | Không ai xem được (một chiều) |
| Khóa xác thực hai bước (chỉ khi phụ huynh tự bật) | Server, `accounts`, **mã hóa AES-GCM** | Kiểm mã 6 số lúc đăng nhập | Tới khi phụ huynh tắt hoặc xóa tài khoản | Không ai xem được; chỉ hiện một lần cho phụ huynh lúc bật (mã QR hay khóa gõ tay) |
| 10 mã dự phòng của xác thực hai bước (chỉ **bản băm HMAC**, thời điểm tạo, đã dùng chưa) | Server, `backup_codes` | Đăng nhập khi mất điện thoại; mỗi mã dùng một lần | Tới khi phụ huynh tạo bộ mới, tắt xác thực hai bước hoặc xóa tài khoản | Không ai xem được; mã gốc chỉ hiện một lần lúc tạo |
| Email Google (nếu đăng nhập bằng Google) | Server, `accounts` | Đăng nhập | Như trên | Chính phụ huynh |
| Tên hiển thị | Server, `accounts` | Hiển thị trên dashboard | Như trên | Chính phụ huynh |
| Mã xác minh quên mật khẩu (chỉ **bản băm**, số lần sai, đã dùng) | Server, `otp_codes` | Chứng minh sở hữu số điện thoại | Hiệu lực 5 phút; bản ghi chỉ chứa bản băm | Không ai xem được |

### B. Trẻ và thiết bị

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Tên trẻ | Server, `children` | Hiển thị trên dashboard và máy trẻ | Đến khi tài khoản bị xóa (chưa có nút xóa riêng một trẻ, mục 6) | Phụ huynh; trẻ (thấy tên mình) |
| Năm sinh | Server, `children` | Xác định nhóm tuổi (6–11) để áp chính sách mặc định. Chỉ lưu **năm**, không lưu ngày sinh | Như trên | Phụ huynh |
| Tên máy, hệ điều hành (Windows 10 hoặc 11) | Server, `devices` | Để phụ huynh phân biệt các máy | Đến khi gỡ thiết bị | Phụ huynh; trẻ |
| Trạng thái máy, lần cuối báo về | Server, `devices` | Hiện trực tuyến hay ngoại tuyến | Đến khi gỡ thiết bị | Phụ huynh; trẻ |
| Thời điểm hai bên đồng ý, phiên bản chính sách đã đồng ý | Server, `devices` | Bằng chứng đồng ý của cả phụ huynh và trẻ | Đến khi gỡ thiết bị | Phụ huynh; trẻ (mục "Lịch sử đồng thuận") |
| Bản băm token làm mới của thiết bị | Server, `devices` | Xác thực máy. Token gốc chỉ trả **một lần** cho máy; từ đó máy đổi nó lấy token truy cập 15 phút (không lưu ở đâu cả, máy chủ kiểm bằng chữ ký) | Đến khi thu hồi hoặc gỡ | Không ai xem được |
| Mã ghép nối 8 ký tự | Server, `pairings` | Ghép nối | Hiệu lực 10 phút; bản ghi mất khi hủy ghép nối hoặc gỡ thiết bị | Phụ huynh |
| Dấu vân tay của máy: SHA-256 của mã máy Windows (`MachineGuid`) cộng một chuỗi riêng của Giờ Xanh, băm ngay trên máy trẻ. Không có thông tin phần cứng, tên máy, tài khoản hay địa chỉ mạng. Tab máy trẻ giả lập trên web gửi một số ngẫu nhiên | Server, `devices.fingerprint` | Đề mục 4.3 P1: token làm mới chép sang máy khác thì không dùng được | Đến khi thu hồi hoặc gỡ (xóa cùng thiết bị) | Không ai xem được (không API nào trả ra) |

### C. Chính sách do phụ huynh đặt

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Quota mỗi ngày, lịch khóa máy, mốc nhắc | Server, `policies`; bản sao trên máy trẻ | Áp dụng quản lý thời gian | Đến khi phụ huynh đổi | Phụ huynh; trẻ (màn Chính sách) |
| Danh sách ứng dụng: tên chương trình, nhóm, quy tắc, giới hạn | Server, `policies`; bản sao trên máy trẻ | Đối chiếu ứng dụng đang mở | Như trên | Phụ huynh; trẻ |
| Danh sách tên miền chặn hoặc cho phép | Server, `policies`; bản sao trên máy trẻ | Chặn website theo danh sách | Như trên | Phụ huynh; trẻ |

### D. Dữ liệu sử dụng

Bảng `usage_events` theo đúng lược đồ của đề F3.1. Từng cột và lý do có mặt (cột nào không giải thích được thì đã bị loại):

| Cột | Mục đích |
|---|---|
| `ts` | Lúc xảy ra sự kiện: xếp vào đúng ngày, bỏ sự kiện quá hạn 90 ngày |
| `device_id`, `child_id` | Sự kiện của máy nào, trẻ nào (1 phụ huynh : n trẻ : m máy); lấy từ token máy, agent không tự khai |
| `type` | Một trong 9 loại của đề: `app_start`, `app_stop` (hết một quãng dùng ứng dụng), `domain_query`, `blocked_app`, `blocked_domain`, `quota_warning`, `locked`, `unlock_request` (trẻ xin vượt quy tắc), `override_granted` (bố mẹ cho vượt, máy đã áp dụng) |
| `subject` | Mã ứng dụng, hoặc **tên miền cấp hai** (`www.lop5.hoc.edu.vn` lưu thành `hoc.edu.vn`); không bao giờ là địa chỉ đầy đủ |
| `duration_sec` | Độ dài quãng dùng (`app_stop`, `domain_query`) hoặc số giờ xin/được cho; 0 với các loại còn lại |
| `policy_id` | Bản chính sách đang áp dụng lúc đó, để biết sự kiện xảy ra theo quy tắc nào |
| `app_start` (có từ 22/11/2026) | Gửi khi trẻ bắt đầu dùng một ứng dụng (đổi ứng dụng, hoặc quay lại sau khi rời máy hay khóa máy): chỉ có **tên ứng dụng**, không có tiêu đề cửa sổ hay nội dung. Dùng để biết ứng dụng mới xuất hiện trên máy trẻ và đối chiếu với `app_stop`. Lưu 90 ngày như các sự kiện khác; hiện chưa có màn nào hiển thị riêng loại này, nên phụ huynh và trẻ thấy cùng một dữ liệu |
| `client_event_id` (kỹ thuật) | Mã agent tự đặt cho mỗi sự kiện: gửi lại khi mất mạng thì không bị đếm hai lần |
| `local_date` (kỹ thuật) | Ngày theo múi giờ của gia đình, để gom báo cáo theo ngày mà không phải đổi múi giờ mỗi lần |

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Tên chương trình đang ở cửa sổ trước nhất (ví dụ `chrome`, viết thường) và số phút dùng | Máy trẻ (sổ tay SQLite, giữ 7 ngày); Server, `usage_events` | Tính quota còn lại; giới hạn theo ứng dụng; báo cáo | **Server: 90 ngày rồi tự xóa** (kiểm mỗi giờ) hoặc xóa ngay khi bấm "Xóa toàn bộ dữ liệu". Máy trẻ: 7 ngày, hoặc xóa ngay khi bị thu hồi hoặc gỡ | Phụ huynh; trẻ |
| Mã băm SHA-256 của tệp chương trình (dấu vân tay của chính ứng dụng, không phải nội dung gì của trẻ). Đường dẫn tệp chỉ nằm trong bộ nhớ agent, không gửi đi | Máy trẻ (`app_hashes` cho tới khi gửi được); Server, trong chính sách (`apps[].sha256`, tối đa 10 mã mỗi ứng dụng) | Đề F2.1: đổi tên tệp vẫn nhận đúng ứng dụng | Theo chính sách; xóa cùng dữ liệu khi bấm "Xóa toàn bộ dữ liệu" trên máy trẻ | Phụ huynh (trong chính sách) |
| Mỗi lần bị chặn: lúc nào, mở ứng dụng bị chặn (mã ứng dụng) hay máy bị khóa (mã lý do: `quota`, `schedule`, `parent`, `tampered`); mỗi mốc cảnh báo 10, 5, 1 phút (`quota_warning`, mã `quota` hoặc `schedule`) | Máy trẻ (hàng đợi gửi bù); Server, `usage_events` (loại `blocked_app`, `locked`, `quota_warning`, không có thời lượng) | Đề F3.2: dashboard có số lần bị chặn | Như dòng "tên chương trình" | Phụ huynh; **trẻ thấy cùng con số** ở Màn hình minh bạch |
| Thời điểm sự kiện và ngày tương ứng | Như trên | Xếp số phút vào đúng ngày; chống gửi trùng | Như trên | Phụ huynh; trẻ |
| Thời gian "rảnh tay" (không đụng chuột, bàn phím) | **Chỉ trong bộ nhớ của agent**, không lưu, không gửi đi | Không tính giờ khi trẻ đã rời máy (quá 5 phút) | Không lưu | Không ai |
| Máy đang khóa hay không (chỉ hỏi **tên** bàn làm việc đang nhận bàn phím, không đọc gì trên màn hình) | **Chỉ trong bộ nhớ của agent**, không lưu, không gửi đi | Đề F1.3: không tính giờ khi máy khóa (Win+L) | Không lưu | Không ai |
| Tên miền đã truy cập (không có đường dẫn, không có nội dung trang) | Server, `usage_events` | Chặn tên miền trong danh sách; báo cáo | Như dòng "tên chương trình". Agent gửi **tên miền bị chặn** (`blocked_domain`, mỗi tên một lần một phút, máy chủ rút về cấp hai) và, từ 21/11/2026, **số phút ước lượng trên từng trang** (`domain_query`, chỉ tên miền cấp hai, chỉ khi trình duyệt ở cửa sổ trước nhất). Máy trẻ giữ số giây theo trang trong sổ tay (`site_usage`, 7 ngày) và danh sách trang vừa hỏi DNS chỉ trong bộ nhớ (3 phút) | Phụ huynh; trẻ |

### E. Yêu cầu của trẻ và lệnh xuống máy

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Yêu cầu của trẻ: loại (xin giờ, mở ứng dụng, mở trang, thu hồi), số phút, tên ứng dụng hoặc tên miền, lý do (tối đa 200 ký tự), lời nhắn, trạng thái, lời nhắn của phụ huynh | Server, `requests` | Phụ huynh duyệt hay từ chối | Tự xóa sau 90 ngày (từ 27/11/2026, kể cả yêu cầu còn dở); xóa ngay khi bấm "Xóa toàn bộ dữ liệu" | Phụ huynh; trẻ |
| Nhiệm vụ phụ huynh giao: tên việc (tối đa 80 ký tự, **mã hóa AES-GCM**), số phút thưởng, trạng thái (đang làm, đã báo xong, đã thưởng, đã hủy), thời điểm | Server, `missions` | Thưởng giờ khi trẻ làm xong việc (điểm cộng của đề F1) | Nhiệm vụ đã xong hoặc đã hủy tự xóa sau 90 ngày; xóa ngay khi bấm "Xóa toàn bộ dữ liệu" | Phụ huynh; trẻ (cùng một danh sách) |
| Lệnh xuống máy (cộng giờ, mở ứng dụng, mở trang, xóa dữ liệu, chính sách mới): loại, trạng thái, số phút, tên ứng dụng hoặc tên miền | Server, `commands` | Đưa thay đổi xuống máy trẻ và theo dõi từng nấc (đã gửi, đã nhận, đã áp dụng) | Tự xóa sau 90 ngày (từ 27/11/2026) | Phụ huynh |

### F. Nhật ký kiểm toán

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Thời điểm, ai làm (phụ huynh, trẻ, hệ thống), hành động, chi tiết. **Gồm cả việc phụ huynh xem báo cáo hay nhật ký** | Server, `audit` | Minh bạch: để trẻ thấy bố mẹ đã xem và đổi gì | Tự xóa sau 90 ngày, cùng hạn với số liệu (từ 27/11/2026; nhật ký của việc xóa dữ liệu cũ được ghi mới nên còn) | Phụ huynh xem toàn bộ; **trẻ xem những dòng của phụ huynh** |
| Địa chỉ IP của phụ huynh lúc làm việc đó (chỉ ở dòng nhật ký của phụ huynh; **không ghi IP của máy trẻ**) | Server, `audit.ip` | Đề F4.4: biết việc nào làm từ đâu; phát hiện người lạ dùng tài khoản | Như dòng trên | **Chỉ phụ huynh**; Màn hình minh bạch của trẻ không có trường này |
| Các lần giờ trên máy bị chỉnh: lúc nào, tới hay lùi bao nhiêu, phát hiện ra sao (không có gì khác về máy) | Máy trẻ (hàng đợi `clock_changes` cho tới khi gửi được); Server, `audit` ("Giờ máy bị đổi") | Đề F1.5: chỉnh đồng hồ không làm tăng quota, và cả hai bên đều biết | Như dòng đầu | Phụ huynh; **trẻ thấy cùng dòng** ở Màn hình minh bạch và thẻ "Giờ máy" của Tray |
| Bản ghi mỗi lần "Xóa toàn bộ dữ liệu" (thời điểm, lệnh) | Server, `deletions` | Chứng minh việc xóa đã thực hiện | Như trên | Phụ huynh |

### G. Trên máy trẻ (OGK-Agent)

| Trường dữ liệu | Lưu ở | Mục đích | Thời hạn lưu | Ai xem được |
|---|---|---|---|---|
| Token máy, địa chỉ máy chủ, mã máy, khóa kiểm chữ ký chính sách | `%ProgramData%\OGK-Agent\agent.db` khi cài cho cả máy (`setup-folder`); `%LOCALAPPDATA%\OGK-Agent\agent.db` khi chạy thử | Nói chuyện với máy chủ; biết chính sách trên máy có bị sửa không (đề F4.3) | Đến khi thu hồi hoặc gỡ (gỡ thì xóa sạch) | Không ai cố ý xem. Cài cho cả máy: chỉ SYSTEM và Administrators đọc được (ACL, đề F5.7). Token và khóa kiểm chữ ký **mã hóa bằng DPAPI** của Windows (đề F5.5): khóa do Windows giữ, chép tệp sang máy khác không giải mã được. Chạy thử trong `%LOCALAPPDATA%`: trẻ đọc được tệp nhưng chỉ thấy token đã mã hóa |
| Chính sách gần nhất, số giây dùng theo ngày và ứng dụng, hàng đợi sự kiện chờ gửi, giờ thưởng, lệnh đã áp dụng | Cùng tệp | Vẫn áp dụng chính sách và đếm giờ khi mất mạng; gửi bù không trùng | Số giây dùng giữ 7 ngày; xóa ngay khi thu hồi hoặc gỡ; lệnh "Xóa toàn bộ dữ liệu" xóa số giây, hàng đợi và giờ thưởng | Trẻ thấy qua Tray |
| Cổng nội bộ và mã bí mật cục bộ (`local_api.json`) | Cùng thư mục | Để biểu tượng khay hỏi agent (không giữ token máy chủ) | Xóa khi agent dừng | Chỉ tiến trình cục bộ của cùng người dùng |

## 3. Dữ liệu KHÔNG thu thập

Tiêu đề cửa sổ; nội dung trang web và địa chỉ đầy đủ (chỉ ghi **tên miền**; proxy HTTP cục bộ đọc đường dẫn của trang http:// để so với danh sách chặn nhưng **không ghi** lại, và không giải mã HTTPS); tin nhắn; phím gõ; ảnh chụp màn hình; camera và micro; mật khẩu; vị trí con trỏ và thao tác chuột (chỉ biết "rảnh tay bao lâu"); vị trí địa lý; danh bạ; tệp của trẻ.

Điều này được bảo đảm trong mã, không chỉ trong lời hứa: cảm biến chỉ đọc **tên chương trình** của cửa sổ trước nhất, thời gian rảnh tay và máy có đang khóa không (`agent/ogk_agent/sensors/windows.py`); lược đồ sự kiện của máy chủ từ chối trường lạ (`extra="forbid"` trong `schemas.UsageEventIn`).

## 4. Ai xem được (tóm tắt)

| Bên | Xem được gì | Ghi chú |
|---|---|---|
| **Phụ huynh** | Mọi dữ liệu của trẻ mình quản lý | Máy chủ kiểm tra quyền sở hữu ở tầng truy vấn; không thuộc thì trả "không tìm thấy". **Mỗi lần xem báo cáo hay nhật ký đều được ghi lại** trước khi trả dữ liệu |
| **Trẻ** | Đúng dữ liệu phụ huynh xem về mình, cộng danh sách những lần bố mẹ đã xem | Cùng một hàm dựng báo cáo cho cả hai bên |
| **Người vận hành máy chủ** | Có thể đọc cơ sở dữ liệu SQLite | Chạy tại nhà thì là phụ huynh. Trong phạm vi bài nộp là nhóm phát triển và giảng viên khi chấm |
| **Bên thứ ba** | Không | Không bán, không chia sẻ; ứng dụng không gọi ra dịch vụ nào ngoài máy chủ của gia đình |

## 5. Quyền của hai bên và cách thực hiện ngay trong app

| Quyền | Ai | Cách làm |
|---|---|---|
| Xem dữ liệu | Trẻ; phụ huynh | Màn hình minh bạch (trẻ); Tổng quan, Báo cáo, Nhật ký truy cập (phụ huynh) |
| Xóa dữ liệu | Phụ huynh | "Xóa toàn bộ dữ liệu" ở màn Trẻ em và thiết bị: máy chủ xóa ngay, máy trẻ xóa khi nhận lệnh (máy ngoại tuyến thì lệnh nằm chờ). Việc xóa hiện trong nhật ký và Màn hình minh bạch. Ngoài ra dữ liệu sử dụng **tự xóa sau 90 ngày** |
| Thu hồi đồng thuận | Trẻ; phụ huynh | Trẻ gửi yêu cầu, phụ huynh **chỉ xác nhận**; hoặc phụ huynh thu hồi trực tiếp. Sau đó máy ngừng ghi ngay (máy chủ từ chối mọi cuộc gọi của máy với mã 403) |
| Gỡ app | Trẻ; phụ huynh | Trẻ tự gỡ bất cứ lúc nào, kể cả khi mất mạng; phụ huynh gỡ thiết bị khỏi tài khoản, hoặc nhập mật khẩu của mình ngay trên máy trẻ (mật khẩu chỉ gửi tới máy chủ để kiểm, không lưu trên máy trẻ). Phụ huynh được báo; trẻ thấy việc phụ huynh gỡ trong nhật ký |
| Sửa thông tin trẻ | Phụ huynh | Màn Trẻ em và thiết bị, nút "Sửa". Việc sửa được ghi nhật ký để trẻ thấy |

## 6. Bảo vệ dữ liệu và những chỗ chưa khớp

**Đã có:** mật khẩu băm scrypt có muối; token thiết bị và mã xác minh chỉ lưu bản băm; TLS 1.2 trở lên cấu hình được (bật bằng cờ của Uvicorn hoặc reverse proxy); kiểm tra quyền sở hữu mọi truy vấn; giới hạn tần suất; lược đồ từ chối trường lạ; "xóa trước, gửi sau" để dữ liệu đã xóa không sống lại.

**Chưa khớp hoặc chưa có (cần nhóm quyết định hoặc làm tiếp):**

1. **Hạn lưu (đã đồng đều từ 27/11/2026).** Màn Chính sách nói "dữ liệu lưu 90 ngày" và nay đúng cho mọi thứ: sự kiện sử dụng, nhiệm vụ đã xong hoặc hủy, yêu cầu, lệnh, bản ghi xóa dữ liệu và nhật ký truy cập (`retention.py`, test `test_retention_also_purges_old_requests_commands_and_audit_but_keeps_fresh_ones`). Nhóm chọn một hạn chung thay vì giữ nhật ký lâu hơn: nhật ký chỉ có ích cho trẻ khi còn gần với những gì xảy ra, và giữ lâu hơn số đã công bố là thu thập vượt mức cần thiết.
2. **Xóa tài khoản (từ 27/11/2026):** nút "Xóa tài khoản" xóa tài khoản và dữ liệu của mọi con (trẻ, máy, chính sách, sự kiện, yêu cầu, lệnh, nhật ký); cần mật khẩu (tài khoản Google: gõ lại tên đăng nhập) và mã hai bước nếu bật; máy trẻ đang được quản lý ngừng ghi ngay. **Vẫn chưa có** xóa riêng một trẻ (chỉ xóa dữ liệu của trẻ). Bản sao lưu cơ sở dữ liệu do người vận hành giữ vẫn chứa dữ liệu cũ cho tới khi họ xóa.
3. **Mã hóa khi lưu (từ 22/11/2026):** số điện thoại, email Google, tên phụ huynh, tên trẻ và tên máy được mã hóa AES-256-GCM trong cơ sở dữ liệu. Năm sinh, số phút dùng, tên ứng dụng, tên miền vẫn lưu rõ để máy chủ tính báo cáo; tệp cơ sở dữ liệu vẫn cần được giữ kín.
4. **Vị trí dữ liệu agent (đã xử lý từ 21/11/2026).** Khi cài dịch vụ (`setup-folder`), dữ liệu nằm ở `%ProgramData%\OGK-Agent` với ACL chỉ SYSTEM và Administrators được ghi, nên tài khoản trẻ (người dùng tiêu chuẩn) không sửa được. Khi chạy thử không cài dịch vụ thì dữ liệu vẫn ở `%LOCALAPPDATA%\OGK-Agent`, trẻ đọc và sửa được.
5. **Tên miền:** đã thu từ 21/11/2026 qua DNS proxy của agent (bị chặn và thời gian trên từng trang), đúng như nội dung đồng thuận "Tên các trang web bạn vào và khoảng bao lâu". Thời gian là ước lượng từ DNS, không phải đo chính xác.
6. **Đăng nhập Google và SMS** đang giả lập. Đăng nhập Google tin email gửi lên mà chưa kiểm tra `id_token` của Google, nên từ 27/12/2026 máy chủ **chỉ cho dùng ở chế độ phát triển** (`OGK_DEV_MODE`); chạy thật thì từ chối (403). Trước đó, ai biết email Google của phụ huynh đều có thể vào tài khoản chưa bật xác thực hai bước và xem dữ liệu của trẻ. Mã xác minh qua SMS cũng chỉ hiện trong chế độ phát triển.
7. **Tải báo cáo về máy (từ 22/11/2026):** phụ huynh tải được báo cáo 7 hoặc 30 ngày ra CSV hoặc in ra PDF, gồm đúng những con số màn Báo cáo đang hiện. Tệp nằm trên máy của phụ huynh, ngoài tầm của ứng dụng (không tự xóa sau 90 ngày), nên mỗi lần tải đều ghi nhật ký "Xuất báo cáo" và trẻ thấy trong Màn hình minh bạch.

## 7. Bản dành cho trẻ đọc

### Giờ Xanh biết gì về bạn?

Giờ Xanh giúp bạn và bố mẹ cùng giữ thói quen dùng máy tính. Giờ Xanh **không chạy ngầm**: bạn luôn thấy hình đồng hồ ở góc màn hình.

**Bố mẹ thấy:**

- bạn dùng máy bao lâu mỗi ngày;
- tên các ứng dụng bạn mở (ví dụ "Trình duyệt", "Trò chơi A");
- tên các trang web bạn vào, **không có nội dung trang**;
- những lần bạn xin thêm giờ;
- những lần giờ trên máy bị chỉnh (bạn cũng thấy y hệt ở thẻ "Giờ máy");
- bạn bị chặn bao nhiêu lần (bạn cũng thấy con số này ở "Màn hình minh bạch").

**Bố mẹ KHÔNG thấy:**

- tin nhắn của bạn;
- bạn gõ phím gì;
- ảnh chụp màn hình;
- camera và micro;
- mật khẩu của bạn.

**Bạn cũng thấy y hệt những gì bố mẹ thấy.** Hãy mở "Màn hình minh bạch". Ở đó còn có danh sách những lần bố mẹ đã xem dữ liệu của bạn.

**Giữ bao lâu?** Dữ liệu về bạn chỉ giữ **90 ngày** rồi tự xóa. Nếu bố mẹ xóa dữ liệu của bạn sớm hơn, bạn sẽ thấy việc đó trong "Màn hình minh bạch".

**Bạn làm được gì?**

- **Xin thêm giờ** khi cần làm bài.
- **Xin thu hồi đồng ý:** bố mẹ chỉ có thể bấm "Xác nhận", không từ chối được. Xác nhận xong, Giờ Xanh ngừng ghi ngay.
- **Tự gỡ Giờ Xanh** bất cứ lúc nào. Bố mẹ sẽ được báo.

**Bạn hỏi, mình đáp**

- *Bố mẹ có đọc tin nhắn của mình không?* Không. Giờ Xanh không đọc tin nhắn.
- *Giờ Xanh có nhìn thấy mình qua camera không?* Không. Giờ Xanh không dùng camera.
- *Mình có tắt được Giờ Xanh không?* Có. Bạn gửi yêu cầu thu hồi hoặc tự gỡ. Biểu tượng chỉ biến mất khi Giờ Xanh đã ngừng.
- *Có ai khác xem được dữ liệu của mình không?* Không. Chỉ bố mẹ bạn và chính bạn.

Nếu có điều gì bạn thấy chưa đúng, hãy nói với bố mẹ hoặc gửi cho nhóm làm ra Giờ Xanh: **[email liên hệ của nhóm]**.
