# THREATMODEL: mô hình mối đe dọa của Giờ Xanh (STRIDE) và checklist ASVS

> Soạn ngày 2026-11-17 từ mã trong kho (nhánh `feature/agent-tray-ui`, commit `ef746b8`). **Nhóm đã đọc và duyệt ngày 27/11/2026.**
> **Cập nhật 2026-11-17** (nhánh `feature/sua-loi-nho-xac-thuc`, chưa commit): mật khẩu nay tối thiểu 10 ký tự và khóa đăng nhập sau 5 lần sai; server từ chối khóa bí mật mặc định khi chạy thật; các mục T01, T13, V2.1.1, V2.1.2, V2.2.1, V6.4 và mục 5 đã theo mã mới.
> Cột "Biện pháp đã có" chỉ ghi những gì **có trong mã hoặc có test**. Cột "Rủi ro còn lại" nói thẳng chỗ chưa làm.
> Tài liệu đi cùng: `docs/PRIVACY.md` (dữ liệu), `docs/ra-soat/01-doi-chieu-yeu-cau.md` (đối chiếu với đề).

## 1. Hệ thống và ranh giới tin cậy

```
  Trình duyệt phụ huynh ──(1) HTTPS, cookie phiên + CSRF──►  OGK-Server  ◄──(2) HTTPS + WebSocket, token truy cập 15 phút──  OGK-Agent
   (web: React)                                       FastAPI + SQLite                                        (máy Windows của trẻ)
                                                                                                                  ▲
                                                                                         (3) 127.0.0.1 + mã bí mật cục bộ
                                                                                                                  │
                                                                                                             Tray UI (khay)
```

| Ranh giới | Bên tin cậy | Bên không tin cậy hoàn toàn |
|---|---|---|
| (1) Trình duyệt và máy chủ | Máy chủ | Mạng (Wi-Fi, nhà mạng), trang web khác trên cùng trình duyệt |
| (2) Agent và máy chủ | Máy chủ | Mạng; **chính máy của trẻ** (trẻ điều khiển được máy này) |
| (3) Tray và agent | Agent | Mọi chương trình và trang web khác trên máy trẻ |
| Máy trẻ | Agent chạy đúng | **Người dùng máy là trẻ**, có thể muốn lách quy tắc (xem mục 3) |

**Tài sản cần bảo vệ:** (A1) tài khoản và phiên của phụ huynh; (A2) dữ liệu sử dụng và thông tin của trẻ; (A3) chính sách; (A4) token thiết bị; (A5) tính trung thực của bộ đếm giờ; (A6) kênh agent và máy chủ; (A7) cổng nội bộ; (A8) sổ tay agent; (A9) máy chủ và cơ sở dữ liệu.

**Tác nhân:** kẻ ngoài mạng; trang web độc; chương trình lạ trên máy trẻ; **chính trẻ**; phụ huynh lạm quyền hoặc người lạ dùng sản phẩm để theo dõi lén; người vận hành máy chủ.

## 2. Bảng STRIDE

Chữ cái: **S** giả mạo, **T** sửa đổi, **R** chối bỏ, **I** lộ thông tin, **D** từ chối dịch vụ, **E** nâng quyền. "Mức" là mức rủi ro **hiện tại** (khả năng nhân tác hại): Cao, TB (trung bình), Thấp.

| ID | Tài sản | STRIDE | Kịch bản | Mức | Biện pháp đã có (bằng chứng) | Rủi ro còn lại và việc cần làm |
|---|---|---|---|---|---|---|
| T01 | A1 | S | Kẻ ngoài vét hoặc đoán mật khẩu phụ huynh | TB | scrypt có muối (`security.hash_password`); một thông điệp lỗi chung và băm giả khi không có tài khoản; 300 yêu cầu mỗi phút mỗi IP (`RateLimitMiddleware`); khóa theo tên đăng nhập (`main.py`, `login_failures`); test `test_repeated_failed_logins_are_throttled`, `test_four_wrong_passwords_do_not_lock_and_a_right_one_clears_the_count`, `test_the_reset_password_must_also_have_at_least_ten_characters` | Mật khẩu tối thiểu 10 và khóa sau 5 lần sai trong 15 phút (đúng đề, sửa 17/11/2026). Còn yếu: khóa theo **chuỗi gõ vào** (tên đăng nhập và số điện thoại của cùng một tài khoản là hai khóa riêng, kẻ xấu có thêm lượt thử); bộ đếm nằm trong RAM. **Từ 22/11/2026:** phụ huynh bật được xác thực hai bước TOTP (`totp.py`, RFC 6238): lộ mật khẩu chưa đủ để vào; mã sai tính vào 5 lần sai; mã đã dùng không dùng lại được; khóa TOTP lưu mã hóa. Còn lại: gộp bí danh về một khóa; TOTP là tùy chọn, chưa bắt buộc; chưa có mã dự phòng |
| T02 | A1 | S, I | Đánh cắp phiên đăng nhập (XSS, máy dùng chung) hoặc giả yêu cầu từ trang khác (CSRF) | TB | **Từ 22/11/2026:** phiên phía máy chủ trong cookie HttpOnly (JavaScript không đọc được), SameSite=Lax, Secure khi chạy thật; mọi thao tác ghi cần `X-CSRF-Token` khớp phiên; đăng xuất xóa phiên trên máy chủ; hạn 12 giờ; đổi mật khẩu xóa mọi phiên; React tự thoát ký tự nên giảm XSS | Máy dùng chung mà không đăng xuất thì phiên sống tới 12 giờ. **Từ 27/11/2026** có CSP (không script inline, nguồn cùng trang) nên XSS khó chạy được mã ngoài |
| T03 | A4 | S | Giả làm máy trẻ bằng token thiết bị đánh cắp từ `agent.db` (trẻ đọc được tệp) | Cao | Máy chủ chỉ lưu bản băm (`security.hash_secret`); thu hồi và gỡ làm token hết tác dụng ngay (403); **cặp token (E2, 21/11/2026):** API chỉ nhận token truy cập 15 phút, token làm mới chỉ đổi được token truy cập; sổ tay mã hóa DPAPI và nằm trong ProgramData có ACL | Lấy được token làm mới (quyền quản trị trên máy trẻ) thì vẫn giả được máy tới khi thu hồi; ràng buộc với dấu vân tay máy (E3) |
| T04 | A6 | S | Đoán mã ghép nối để ghép máy lạ vào tài khoản người khác | Thấp | Mã **8 ký tự** trên bảng 30 ký tự (từ 22/11/2026, khoảng 6,6 × 10^11 khả năng); hết hạn 10 phút; 10 lần mỗi phút mỗi IP và tối đa 5 lần thử; mã mới vô hiệu mã cũ; **token chỉ cấp khi trẻ tự đồng ý**; test `test_guessing_codes_is_throttled`, `test_old_code_stops_working_after_regenerate` | Mã đọc qua điện thoại có thể bị nghe lén trong 10 phút hiệu lực: vẫn cần trẻ tự đồng ý trên máy đó |
| T05 | A3, A5, A8 | T | **Chính trẻ sửa sổ tay agent** để xóa số giây đã dùng, tăng quota hoặc giờ thưởng | Cao | **Chính sách đã ký HMAC từ 21/11/2026:** sửa chính sách trong sổ tay thì agent khóa máy và tải lại bản đúng; bản tải về sai chữ ký bị từ chối | Khóa ký nằm cùng tệp nên trẻ thay được cả khóa: cần ACL (lát 4, C2) và DPAPI (C6). Số giây đã dùng và giờ thưởng chưa được ký; máy chủ là nguồn sự thật cho số phút đã gửi |
| T06 | A5 | T | **Chính trẻ chỉnh đồng hồ hệ thống** (lùi giờ, đẩy qua nửa đêm) để có thêm quota | Cao | **Đã chặn từ 21/11/2026:** agent tính theo giờ thật = giờ máy + độ lệch; phát hiện nhảy giờ bằng `time.monotonic()` (ngưỡng 5 giây) và đối chiếu `serverTime` mỗi heartbeat (ngưỡng 60 giây); mỗi lần đổi giờ thành một dòng nhật ký "Giờ máy bị đổi" mà phụ huynh và trẻ cùng thấy. Lùi 3 giờ không thêm quota, đẩy qua nửa đêm không sang ngày mới, lùi khỏi giờ ngủ vẫn khóa | Còn lại: đổi giờ lúc agent tắt và mất mạng thì chỉ bắt được khi kết nối lại. Trước khi sửa, **đã thử thật** (báo cáo mạng, M6.2): đẩy đồng hồ sang ngày mai làm "đã dùng hôm nay" về 0 |
| T07 | A5 | D, E | **Chính trẻ kết thúc tiến trình agent hoặc Tray** để thoát quản lý | TB | Tray nói thẳng "agent không chạy" thay vì im lặng; trẻ được gỡ hợp pháp theo thiết kế (Quy định 4); máy chủ hiện "ngoại tuyến" sau 180 giây | Hiện chạy bằng dòng lệnh nên đóng cửa sổ là dừng, không tự khởi động lại. Windows Service cộng Service Recovery (lát 4). **Không** chống gỡ: đó là chủ ý, phụ huynh vẫn thấy "Đã gỡ app" hoặc "ngoại tuyến" |
| T08 | A5 | E | **Chính trẻ vượt bộ lọc website:** đổi DNS thủ công (8.8.8.8), DoH, DoT, VPN hoặc proxy công cộng, truy cập bằng địa chỉ IP | Cao | DNS proxy của agent chặn tên miền và tên miền con (F2.3); **từ 22/11/2026** chặn điểm cuối DoH, canary `use-application-dns.net`, chính sách tắt DoH cho Chrome, Edge, Brave, Firefox (`doh.py`, `service.DOH_POLICIES`) và tường lửa chặn DNS đi thẳng cổng 53, 853 cho người dùng đăng nhập (`service.FIREWALL_RULES`); cả hai chỉ khi `--enforce` | Phân tích 9 kỹ thuật và đối phó ở `BaoCaoKyThuatMang` (M3): chặn cổng 53 ra ngoài `127.0.0.1`, chặn điểm cuối DoH, canary NXDOMAIN. Chấp nhận rủi ro với Safe Mode và khởi động từ USB; cố ý không đăng ký dịch vụ vào SafeBoot vì đó là một dạng chống gỡ cài đặt (Quy định 4). **Đã thử thật 27/11/2026:** bật Cloudflare WARP (cài sẵn, tài khoản quản trị) thì DNS của card đổi sang bộ phân giải của WARP và `facebook.com` mở được; vào Safe Mode (cần mật khẩu quản trị) thì dịch vụ không chạy (mã 1084) nhưng máy không có mạng vì Wi-Fi không được nạp. **Đã thử thật** (M3) bằng tiến trình thường: hỏi thẳng 1.1.1.1 và 9.9.9.9 qua UDP 53, DoH tới địa chỉ IP, DoT cổng 853 và vào thẳng bằng IP đều được; ghi registry để đổi DNS thì bị từ chối |
| T09 | A5 | E | **Chính trẻ dùng tài khoản Administrators** (hoặc cài lại phần mềm) nên mọi chặn vô nghĩa | Cao | Không kiểm tra | Hướng dẫn cài tài khoản trẻ ở nhóm Users; agent **cảnh báo** (không dừng) nếu tiến trình chạy dưới tài khoản quản trị |
| T10 | A2 | S, I | **Sản phẩm bị lạm dụng để theo dõi người lớn** hoặc theo dõi lén (stalkerware): kẻ cài lên máy người khác và giấu | Cao | Trẻ phải **tự gõ "đồng ý" trên chính máy** mới có token (`agent/enroll.is_agreement`, test `test_child_declining_keeps_the_device_inactive`); biểu tượng luôn hiện, không có nút ẩn hay thoát; thu hồi và gỡ rõ ràng; **dữ liệu tối thiểu** (không phím, không ảnh màn hình, không tiêu đề cửa sổ); ghi cả việc phụ huynh xem; nêu phạm vi hợp pháp trong `PRIVACY.md` | **Agent không tự dừng khi Tray không chạy** (`run` chạy một mình vẫn đếm). Cần watchdog: không có biểu tượng thì agent tự dừng; thông báo định kỳ "Giờ Xanh đang chạy"; không có chế độ cài im lặng. Không kiểm tra được quan hệ giám hộ, chỉ ngăn ở mức thiết kế |
| T11 | A6 | I, T | Nghe lén hoặc sửa dữ liệu trên đường truyền (Wi-Fi công cộng) | TB | TLS 1.2 trở lên (Uvicorn `--ssl-*`, README server có công thức tạo CA gia đình); **agent ghim chứng chỉ** lúc ghép nối và từ chối máy chủ không khớp trong bắt tay TLS, trước khi gửi token (HTTPS và `wss://`, `agent/tls.py`, từ 21/11/2026); agent không ghép nối qua `http://` tới máy khác; cổng nội bộ chỉ nghe `127.0.0.1` | Lần ghép nối đầu là tin-lần-đầu nếu bố mẹ không so dấu vân tay (hoặc không dùng `--ca`); WebSocket của web đặt token trên URL (vào log): dùng vé WebSocket dùng một lần |
| T12 | A2 | I | **IDOR:** tài khoản A đọc hoặc sửa dữ liệu trẻ của tài khoản B | Thấp | `deps.owned_child`, `owned_device` ở mọi truy vấn, không thuộc thì 404; token phụ huynh và token thiết bị tách bạch; test `test_another_account_cannot_see_or_touch_my_children_and_devices`, `test_snapshot_needs_the_right_kind_of_token` | Mỗi endpoint mới phải có test tương ứng |
| T13 | A9 | I | Lộ file SQLite (sao lưu rơi ra ngoài, máy chủ bị xâm nhập) | TB | Mật khẩu, mã xác minh, token chỉ lưu bản băm; dữ liệu tối thiểu; **từ 22/11/2026 số điện thoại, email, tên phụ huynh, tên trẻ, tên máy mã hóa AES-256-GCM** (`field_crypto.py`, khóa `OGK_DATA_KEY`) | Năm sinh, số phút dùng, tên miền và mô tả nhật ký vẫn rõ; ai lấy được cả tệp lẫn biến môi trường thì đọc được hết; `OGK_SECRET_KEY` có giá trị mặc định cứng, nhưng từ 17/11/2026 server từ chối khởi động khi chạy thật mà dùng khóa đó (`Settings.check_secret_key`). Đặt quyền tệp; giữ `OGK_DATA_KEY` ngoài máy chủ |
| T14 | A2 | R | Chối bỏ: phụ huynh nói "tôi không xem", trẻ nói "tôi không đồng ý" | TB | Nhật ký kiểm toán ghi cả việc **xem** và đổi (`audit.record`, `routers/reports.py`); thời điểm đồng ý của hai bên cộng phiên bản chính sách (`devices.parent_consent_at`, `child_consent_at`); test `test_parent_viewing_the_report_is_logged_and_the_child_can_see_it` | Từ 17/11/2026 đã ghi IP của phụ huynh (`audit.current_ip`, chỉ phụ huynh thấy); người vận hành vẫn sửa được cơ sở dữ liệu. Nhật ký chỉ thêm, nối chuỗi băm (tùy chọn) |
| T15 | A1, A9 | D | Dội yêu cầu hoặc cố ý đăng nhập sai để **khóa tài khoản nạn nhân** | TB | Giới hạn 300 yêu cầu mỗi phút mỗi IP; test `test_rate_limit_middleware_answers_429_with_retry_after` | Bộ đếm nằm trong RAM, chỉ đúng với một tiến trình; khóa theo tên đăng nhập (kẻ xấu khóa được người khác). Khóa theo cặp (tên, IP); bộ đếm dùng chung nếu chạy nhiều tiến trình |
| T16 | A5, A9 | D | Máy chủ ngừng hoặc mất mạng lâu: trẻ bị khóa oan hoặc mất dữ liệu | Thấp | Chính sách đệm cục bộ; hàng đợi sự kiện; gửi bù có khóa chống trùng; test `test_offline_agent_keeps_counting_and_catches_up_later`. **Fail-open có báo sau 7 ngày (21/11/2026):** quá 7 ngày không liên lạc thì chỉ nhắc, báo rõ cho trẻ, vẫn đếm giờ (mục P5) | Chỉnh đồng hồ lúc agent tắt và không có mạng có thể làm hết hạn sớm |
| T17 | A7 | E | Trang web độc hoặc DNS rebinding gọi cổng `127.0.0.1` của agent để gỡ app hay xin giờ thay trẻ | Thấp | Mã bí mật cục bộ, từ chối mọi yêu cầu có `Origin`, kiểm tra `Host`, giới hạn kích thước và thời gian đọc (`agent/local_api.py`); test `test_a_web_page_cannot_call_even_with_the_secret`, `test_a_foreign_host_name_is_refused_against_dns_rebinding`, `test_without_the_secret_nothing_is_answered` | Mọi chương trình cùng người dùng đọc được mã trong `local_api.json`: chấp nhận được, vì các thao tác trong cổng đều là thao tác trẻ vốn được phép |
| T18 | A2 | T | Có token thiết bị thì gửi sự kiện giả hoặc gửi trùng để làm sai báo cáo | Thấp | Khóa chống trùng (`uq_usage_dedupe`); từ chối thời điểm ở tương lai quá 5 phút hoặc quá hạn lưu; tối đa 500 sự kiện mỗi lô; `extra="forbid"`; test `test_ingest_dedupes_resent_batches_and_ignores_bad_timestamps` | Không phân biệt được sự kiện thật với giả khi token bị đánh cắp: giảm bằng T03 |
| T19 | A2 | E | **Phụ huynh lạm quyền:** ép trẻ đồng ý, xem dữ liệu quá mức, hoặc từ chối cho trẻ rút | TB | Trẻ tự đồng ý trên máy của mình; yêu cầu thu hồi **không thể từ chối** (duyệt hay từ chối đều 409, test `test_revoke_request_can_only_be_confirmed_never_rejected_or_approved_like_others`); trẻ tự gỡ không cần ai; trẻ thấy mọi lần phụ huynh xem | Không ngăn được việc ép buộc ngoài đời. Nêu rõ trong tài liệu: Giờ Xanh là công cụ đồng hành, không thay thế đối thoại trong gia đình |
| T20 | A5, A7 | T | **Chính trẻ gửi mẫu cảm biến giả** qua cổng nội bộ (mã bí mật cục bộ nằm trong thư mục trẻ đọc được, vì Tray chạy dưới tài khoản của trẻ): khai đang rảnh tay, hay khai đang mở ứng dụng học tập trong khi chơi | TB | Từ 21/11/2026 (lát 4, C1) Tray lấy mẫu và gửi agent; agent nhận đúng 5 trường, kiểm kiểu từng trường (`local_api._sample`) và kiểm **mã tiến trình được báo đúng là tệp chương trình được báo, đang chạy** (`PushedSensor.verify`, test `test_a_sample_whose_process_does_not_match_the_reported_program_is_dropped`); mẫu cũ quá 10 giây không được dùng | Ứng dụng nào đang ở trước mặt và thời gian rảnh tay **không kiểm được từ session 0**: đây là giới hạn của kiến trúc dịch vụ cộng Tray (`Architecture.md` mục 2.3). Hướng giảm: dịch vụ tự liệt kê tiến trình đang chạy trong phiên của trẻ và đối chiếu, coi bất thường (luôn rảnh tay mà trò chơi vẫn chạy) là đáng ngờ |

## 3. Hai kịch bản bắt buộc

### 3.1. "Chính trẻ là người tấn công" (T03, T05 đến T09)

Trẻ **sở hữu và điều khiển** chiếc máy mà agent chạy trên đó, nên mọi cơ chế chỉ dựa vào "máy trẻ tự giác" đều yếu. Các đường tấn công theo mức dễ làm:

1. **Đổi DNS, bật DoH hoặc dùng VPN** (T08): dễ nhất; VPN đã cài sẵn thì bật lên không cần quyền quản trị (suy ra, WARP thử trên tài khoản quản trị). Cách đối phó nằm ở tầng mạng (chặn cổng 53 ra ngoài, chặn điểm cuối DoH, canary); VPN thì không chặn được (đã thử thật 27/11).
2. **Chỉnh đồng hồ** (T06): cần quyền đổi giờ. Agent cần đối chiếu giờ máy chủ, không tin giờ tường.
3. **Sửa sổ tay hoặc đọc token** (T03, T05): dễ vì dữ liệu nằm ở `%LOCALAPPDATA%`. Cần ProgramData với ACL (chỉ SYSTEM và Administrators ghi) và ký chính sách.
4. **Kết thúc tiến trình hoặc gỡ** (T07): không ngăn, **chủ ý**; mục tiêu là phụ huynh biết (ngoại tuyến, "Đã gỡ app").
5. **Dùng tài khoản quản trị** (T09): nếu trẻ là Administrators thì không còn gì giữ được. Điều kiện tiên quyết là tài khoản trẻ ở nhóm Users.

**Giới hạn đã chấp nhận:** Giờ Xanh dựa trên đồng thuận chứ không phải khóa cứng. Không đi tìm cách chống gỡ hay che giấu (Quy định 4 cấm và đề cũng cấm chế độ ẩn). Trẻ quyết tâm lách vẫn lách được; app chỉ bảo đảm việc đó **để lại dấu vết và phụ huynh biết**.

### 3.2. "Sản phẩm bị lạm dụng để theo dõi người lớn" (T10, T19)

Kẻ muốn theo dõi lén (người yêu, vợ chồng, đồng nghiệp) sẽ muốn: cài không ai biết, giấu biểu tượng, thu nhiều thứ, khó gỡ. Giờ Xanh được thiết kế để **làm trái từng điều đó**:

| Điều kẻ xấu cần | Giờ Xanh chặn thế nào |
|---|---|
| Cài mà người kia không biết | Người dùng máy phải **tự gõ "đồng ý"** trên chính máy mới có token; không có đường cài im lặng |
| Giấu biểu tượng | Biểu tượng luôn hiện; Tray không có nút ẩn hay thoát |
| Thu nhiều (tin nhắn, phím, màn hình) | Không có trong mã; máy chủ từ chối mọi trường lạ |
| Khó gỡ | Người dùng máy tự gỡ bất cứ lúc nào, kể cả khi mất mạng |
| Người kia không biết mình bị xem gì | Màn hình minh bạch hiện đúng dữ liệu, cộng danh sách những lần người quản lý đã xem |

**Còn hở:** agent chạy một mình bằng dòng lệnh (không có Tray) vẫn đếm giờ. Cần ràng buộc "không có biểu tượng thì agent tự dừng" (đề, mục F5) và thông báo định kỳ. Đây là việc ưu tiên cao trước khi gọi sản phẩm là an toàn khỏi lạm dụng.

## 4. Checklist ASVS (OWASP ASVS 4.0.3, rút gọn)

Chọn các mục tiêu biểu ở các chương V1 đến V14; đối chiếu **thủ công** với mã, chưa chạy công cụ quét tự động.

| Mục ASVS | Yêu cầu (rút gọn) | Tình trạng | Ghi chú và bằng chứng |
|---|---|---|---|
| V1.1.2 | Mô hình hóa mối đe dọa cho thay đổi thiết kế | Một phần | Tài liệu này; cần cập nhật mỗi khi thêm tính năng |
| V2.1.1 | Mật khẩu tối thiểu 12 ký tự | **Chưa** | Mã đặt 10 (`schemas.MIN_PASSWORD_LENGTH`), đúng đề; chưa tới mức 12 của ASVS |
| V2.1.2 | Cho phép ít nhất 64 ký tự, từ chối trên 128 | Đạt | `Field(min_length=MIN_PASSWORD_LENGTH, max_length=128)`: từ 10 đến 128 ký tự |
| V2.8.1 | Mã một lần theo thời gian (TOTP) | Đạt | RFC 6238 bằng thư viện chuẩn, lệch ±30 giây, chống dùng lại (`totp_last_step`), khóa mã hóa AES-GCM; mã QR vẽ ở trình duyệt; 10 mã dự phòng dùng một lần, chỉ lưu bản băm HMAC (27/11/2026); test `test_codes_match_the_rfc_6238_test_vectors`, `test_a_backup_code_signs_in_once_when_the_phone_is_lost` |
| V2.2.1 | Chống vét mật khẩu, khóa tài khoản | Một phần | Giới hạn theo tên đăng nhập và theo IP; khóa tạm sau 5 lần sai trong 15 phút (đúng đề). Còn yếu: khóa theo chuỗi gõ vào (tên đăng nhập và số điện thoại là hai khóa riêng); bộ đếm nằm trong RAM |
| V2.4.1 | Băm mật khẩu bằng hàm được chấp nhận, có muối | Đạt | scrypt `n=2^14, r=8, p=1`, muối 16 byte (`security.hash_password`) |
| V2.5 | Khôi phục mật khẩu an toàn | Một phần | Mã 6 số dùng một lần, hạn 5 phút, tối đa 5 lần thử, chỉ lưu bản băm; **gửi SMS đang giả lập** (ASVS coi SMS là kênh hạn chế) |
| V3.3.1 | Đăng xuất và hết hạn làm token mất hiệu lực | Đạt | `POST /auth/logout` xóa phiên phía máy chủ; hết 12 giờ thì 401 (`sessions.py`) |
| V3.4.1 đến V3.4.3 | Cookie phiên có Secure, HttpOnly, SameSite | Đạt | `ogk_session`: HttpOnly, SameSite=Lax, Secure khi không ở chế độ phát triển |
| V4.1.1 | Kiểm soát truy cập ở tầng dịch vụ tin cậy | Đạt | Phụ thuộc `current_account`, `current_device`, `owned_child` chạy phía máy chủ |
| V4.2.1 | Chống IDOR | Đạt | `owned_child`, `owned_device`; test `test_another_account_cannot_see_or_touch_my_children_and_devices` |
| V4.1.3 | Đặc quyền tối thiểu cho quản trị | Đạt | Vai trò `admin` chỉ thấy danh sách tài khoản và số lượng, không thấy dữ liệu của trẻ; cấp quyền bằng dòng lệnh trên máy chủ (`routers/admin.py`) |
| V5.1.3 | Kiểm tra đầu vào bằng danh sách cho phép | Đạt | Pydantic `Literal`, `pattern`, `extra="forbid"` (`schemas.py`) |
| V5.3.4 | Truy vấn tham số hóa hoặc ORM | Đạt | SQLAlchemy ở mọi truy vấn |
| V6.2.2 | Thuật toán mật mã đã được kiểm chứng | Đạt | scrypt, SHA-256, HS256, AES-256-GCM của `cryptography`, `hmac.compare_digest` (không tự chế) |
| V6.3.1 | Số ngẫu nhiên bằng bộ sinh an toàn mật mã | Đạt | `secrets`, `os.urandom` (`security.py`) |
| V6.4 | Quản lý bí mật | Một phần | `OGK_SECRET_KEY` đọc từ biến môi trường; khóa mặc định chỉ chạy được ở chế độ phát triển, chạy thật thì server từ chối khởi động (`Settings.check_secret_key`); chưa dùng DPAPI hay kho khóa |
| V7.1 | Không ghi thông tin xác thực vào log | Một phần | Chưa rà soát toàn bộ log; mã không cố ý ghi mật khẩu |
| V8 | Bảo vệ dữ liệu: phân loại, hạn lưu, quyền xóa | Một phần | `PRIVACY.md`; tự xóa 90 ngày chỉ áp cho `usage_events`; trường định danh mã hóa AES-GCM |
| V9.1.1 | TLS cho mọi kết nối của máy khách | Đạt (agent) | Agent bắt buộc HTTPS khi máy chủ ở máy khác và ghim chứng chỉ (E1); dashboard web theo `VITE_API_URL`, phụ huynh tự đặt `https://` |
| V11.1 | Luồng nghiệp vụ theo đúng thứ tự | Đạt | Máy trạng thái lệnh `sent → received → applied` không nhảy lùi (`services/commands._TRANSITIONS`); test `test_command_steps_cannot_skip_backwards_or_repeat` |
| V13.1 | API không để lộ bí mật trên URL | Một phần | Token WebSocket của web nằm trên URL (`?token=`) |
| V13.2.3 | Chống CSRF cho REST dùng cookie | Chưa áp dụng | Không dùng cookie nên không có CSRF; đề vẫn yêu cầu chống CSRF cho mọi thao tác ghi |
| V14.4 | Tiêu đề bảo mật HTTP (CSP, HSTS, nosniff) | Đạt (27/11/2026) | Máy chủ: `SecurityHeadersMiddleware` đặt nosniff, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, CSP `default-src 'none'` và `no-store` cho mọi trả lời API, HSTS khi là HTTPS; test `tests/test_security_headers.py`. Web: CSP chèn lúc build (`web/csp.ts`: chỉ nguồn cùng trang, không script inline, font đóng gói cùng ứng dụng), thử trên bản build nối máy chủ thật không có vi phạm. Giới hạn: thẻ `<meta>` không mang được `frame-ancestors`, cần máy chủ tĩnh gửi tiêu đề HTTP (`npm run preview` đã gửi) |
| V14.2 | Quản lý và rà soát thư viện phụ thuộc | Chưa | Chưa có quét tự động (`npm audit`, `pip-audit`) trong quy trình |

## 5. Việc nên làm theo thứ tự (rút từ bảng trên)

1. **Agent tự dừng khi không có biểu tượng** (T10) và thông báo định kỳ: đóng lỗ hổng lạm dụng.
2. **Đối chiếu giờ máy chủ và chống chỉnh đồng hồ** (T06): đồng thời làm M6 của đề.
3. **ACL cho dữ liệu agent** (T03, T05): cần lát 4.
4. **Đã làm 17/11/2026:** hai con số của đề (mật khẩu 10 ký tự, khóa sau 5 lần; T01). Còn lại ở T01: gộp bí danh về một khóa. **TOTP đã có (22/11/2026), cùng mã QR và 10 mã dự phòng dùng một lần khi mất điện thoại (27/11/2026).**
5. **Đã làm:** phiên bằng cookie HttpOnly, hủy phiên phía máy chủ (22/11/2026), CSP và tiêu đề bảo mật (27/11/2026) (T02).
6. **Đã làm 21/11/2026:** ký HMAC cho chính sách (T05) và ghim chứng chỉ (T11).
7. **Đã làm 22/11/2026:** AES-GCM cho trường nhạy cảm (T13). Từ chối khóa bí mật mặc định đã làm ngày 17/11/2026.
8. Nối chuỗi băm cho nhật ký (T14). Ghi IP đã làm ngày 17/11/2026.
9. Quyết định fail-open có điều kiện (T16) và viết vào báo cáo.

Mọi việc **sửa mã** phải qua hỏi-đáp Quy định 3 trước khi làm.
