# Hỏi-đáp chuẩn bị vấn đáp: câu hỏi và đáp án trong một file

> Soạn ngày 2026-11-17 từ mã, `workflow.md` (mỗi luồng có phần **Mạng**), `docs/bao-cao-web.md` và hai báo cáo nộp. Hình thức chấm có **vấn đáp cá nhân**: mỗi thành viên phải tự giải thích được, không đọc thuộc.
>
> **Cách dùng.** (1) Mỗi người đọc kỹ mục A, B, I và chọn thêm hai mục khác để đào sâu. (2) Luôn nói **trung thực** về "đã làm hay chưa làm": đó là điểm bị hỏi dồn nhiều nhất. (3) Khi bị hỏi về mã, chỉ vào **file và tên hàm** (xem `workflow.md`). (4) Khi không chắc, nói "em chưa kiểm chứng điều này" thay vì đoán.
>
> **Nhãn** ở đầu mỗi câu:
> - **[Đã làm]**: có trong mã và có test hoặc đã chạy thử thật.
> - **[Một phần]**: làm một phần hoặc mới ở bản mô phỏng.
> - **[Thiết kế]**: **chưa có trong mã**; chỉ là thiết kế đã bàn. Không được nói như thể đã làm.
> - **[Lý thuyết]**: kiến thức nền, không gắn với một dòng mã.

| Mục | Chủ đề | Câu |
|---|---|---|
| A | Mở đầu và trạng thái thật | 1 đến 6 |
| B | Kiến trúc và giao thức | 7 đến 19 |
| C | Mạng máy tính nền tảng | 20 đến 33 |
| D | DNS, DNS proxy và các cách vượt (trọng tâm của đề) | 34 đến 52 |
| E | Hệ thống Windows | 53 đến 62 |
| F | Bảo mật | 63 đến 73 |
| G | Dữ liệu, đồng thuận, pháp lý | 74 đến 79 |
| H | Kiểm thử và đo lường | 80 đến 85 |
| I | Câu hỏi "bẫy" và cách trả lời trung thực | 86 đến 95 |
| J | Hỏi khi xem demo | 96 đến 105 |

---

## A. Mở đầu và trạng thái thật

### Câu 1. Giờ Xanh là gì? Nó khác phần mềm theo dõi lén ở đâu? [Đã làm]
**Đáp.** Giờ Xanh (tên kỹ thuật OpenGuard Kids, OGK) giúp phụ huynh và trẻ **cùng** quản lý thời gian dùng máy tính Windows: phụ huynh đặt quota, lịch tuần, danh sách ứng dụng và tên miền; trẻ thấy đồng hồ, xin thêm giờ, và xem lại **đúng dữ liệu** bố mẹ xem. Khác phần mềm theo dõi lén ở sáu điểm có trong mã: (1) **hai bên cùng đồng ý** ở bước ghép nối, trẻ không đồng ý thì không có token; (2) biểu tượng **luôn hiện**, không có nút ẩn hay thoát; (3) trẻ có **Màn hình minh bạch** cùng nguồn dữ liệu, kể cả danh sách những lần bố mẹ đã xem; (4) trẻ **thu hồi hoặc gỡ** được bất cứ lúc nào, phụ huynh không từ chối được yêu cầu thu hồi; (5) **dữ liệu tối thiểu**: không phím, không ảnh màn hình, không tiêu đề cửa sổ; (6) tự xóa sau 90 ngày và có nút xóa toàn bộ.

### Câu 2. Hệ thống gồm những thành phần nào, mỗi thành phần chạy ở đâu? [Đã làm]
**Đáp.** Ba thành phần nói chuyện qua máy chủ: **web** (React, chạy trên trình duyệt của phụ huynh; trên trình duyệt thứ hai còn có "máy trẻ" mô phỏng); **OGK-Server** (FastAPI và SQLite, đặt ở LAN hoặc VPS); **OGK-Agent** (Python, trên máy Windows của trẻ, gồm lõi chạy nền và **Tray UI** hiện biểu tượng ở khay). Hai bên (phụ huynh và trẻ) **không bao giờ nói chuyện trực tiếp**, mọi thứ qua máy chủ, giống hai người cùng nhắn vào một bảng thông báo đặt ở nhà người thứ ba. Chi tiết: `Architecture.md`, `workflow.md` mục 1.

### Câu 3. Hiện sản phẩm làm được gì và CHƯA làm được gì? (câu quan trọng nhất) [Đã làm]
**Đáp.** **Làm được:** web phụ huynh đủ màn (tổng quan, trẻ và thiết bị, yêu cầu, quota và lịch tuần, ứng dụng và tên miền, báo cáo, nhật ký, chính sách); máy chủ đủ chức năng (tài khoản, ghép nối hai bên, chính sách, lệnh, yêu cầu, báo cáo, nhật ký, WebSocket, tự xóa 90 ngày, xóa toàn bộ dữ liệu); agent **lát 1 và 2** (ghép nối có đồng ý của trẻ, heartbeat, đếm giờ bằng cảm biến Windows thật, sổ tay SQLite, chuông WebSocket, Tray UI); **449 test đều đạt** (web 166, server 94, agent 189). **Chưa làm:** agent **chưa chặn thật** (chỉ ghi nhật ký và báo cho trẻ), **chưa là Windows Service**, **chưa có DNS proxy** (nên chưa có chặn website, SafeSearch, đối phó DoH), chưa ký chính sách bằng HMAC, chưa chống chỉnh đồng hồ, chưa ghim chứng chỉ, chưa có chuỗi cảnh báo 10/5/1 phút. Nói thẳng điều này trước khi thầy hỏi; bảng đầy đủ ở `01-doi-chieu-yeu-cau.md`.

### Câu 4. Vì sao agent chưa chặn thật? [Một phần]
**Đáp.** Agent được chia **5 lát** và làm tuần tự, mỗi lát hỏi-đáp trước (Quy định 3): lõi, Tray UI, chặn thật, Windows Service, DNS proxy. Lát 1 và 2 xong. "Chặn thật" (khóa máy, kết thúc tiến trình) cố ý làm **sau** khi quyết định đã được thử kỹ, vì lỗi lúc phát triển mà khóa nhầm máy thì rất khó chịu: lớp `Actions` hiện là `LogOnlyActions` chỉ ghi "đáng lẽ sẽ khóa máy", và điểm nối để thay bằng lớp chặn thật là `cli.py` (chỗ tạo `Agent(...)`) cùng `actions.py`. Luật quyết định `policy.evaluate` đã có và có 21 test.

### Câu 5. Vì sao chọn Python, FastAPI, SQLite? [Lý thuyết]
**Đáp.** Đề quy định công nghệ (Python 3.11 trở lên, FastAPI, SQLite, SQLAlchemy, Uvicorn). FastAPI cho kiểm tra dữ liệu bằng Pydantic (từ chối trường lạ), tài liệu API tự sinh, và chạy bất đồng bộ trên ASGI. SQLite đủ cho quy mô gia đình, không cần cài máy chủ riêng; bật chế độ **WAL** (ghi nhật ký trước) để người đọc và người ghi không chặn nhau (agent ghi sự kiện trong lúc dashboard đọc báo cáo). Giới hạn: SQLite chỉ một người ghi tại một thời điểm, và bộ đếm tần suất nằm trong RAM nên chỉ đúng với một tiến trình.

### Câu 6. "Máy chủ giả" trong web để làm gì? [Đã làm]
**Đáp.** Web chạy hai chế độ cùng giao diện: `npm run dev` dùng một "máy chủ giả" viết bằng TypeScript lưu trong `localStorage`, có dữ liệu mẫu và đồng hồ giả (thứ Năm 22/10/2026, 20:30), dùng để trình bày và để chạy test dữ liệu; `npm run dev:api` nối OGK-Server thật. Hai chế độ cùng một hình dạng dữ liệu (`AppState`) nên giao diện không phải đổi. **Phải nói rõ** khi demo bản mô phỏng: tab "máy trẻ" mô phỏng agent, không chặn gì thật.

---

## B. Kiến trúc và giao thức

### Câu 7. Phụ huynh bấm "Duyệt 30 phút": chuyện gì xảy ra từ đầu đến cuối? [Đã làm]
**Đáp.** (1) Web gọi `POST /requests/{id}/approve`. (2) Máy chủ kiểm tra quyền sở hữu, tạo **lệnh** `grant-time` ở trạng thái `sent` trong cơ sở dữ liệu, ghi nhật ký, rồi rung **chuông** qua WebSocket tới máy trẻ (`ws.notify`). (3) Agent nhận chuông, gọi ngay một heartbeat, nhận danh sách lệnh chờ. (4) Agent báo `received`, áp dụng (cộng giờ vào sổ tay), báo `applied` (`POST /commands/{id}/ack`). (5) Khi `applied`, máy chủ cộng `bonus_minutes` (`apply_effects`). (6) Web hỏi lại trạng thái (2,5 giây một lần) và thấy ba nấc "Đã gửi, Máy trẻ đã nhận, Đã áp dụng". Có chuông thì cả chuỗi mất khoảng 1 giây; không có chuông thì tối đa một chu kỳ heartbeat (60 giây). Test: e2e `test_extra_time_from_the_parent_is_applied_on_both_sides`.

### Câu 8. Heartbeat là gì? Vì sao 60 giây? Agent gửi gì? [Đã làm]
**Đáp.** Heartbeat là tín hiệu "tôi còn sống" gửi định kỳ, ở đây là `POST /events/heartbeat` mỗi 60 giây (đề quy định). Agent gửi phiên bản chính sách đang giữ (`policyVersion`) và phiên bản app; máy chủ trả `latestPolicyVersion`, cờ `policyStale` (lệch bản thì agent tải lại), và **danh sách lệnh đang chờ**. Máy chủ dựa vào đó để hiện **trực tuyến hay ngoại tuyến** (im lặng quá 180 giây là ngoại tuyến). Khác đề một chút: số phút đã dùng đi qua `POST /events` theo lô, không nằm trong heartbeat. Con số 60 giây là sự dung hòa giữa độ trễ chính sách (≤60 giây theo đề) và tải mạng.

### Câu 9. Vì sao cần cả polling, heartbeat và WebSocket? [Đã làm]
**Đáp.** Ba cách "biết có thay đổi" bổ trợ nhau. **Polling** (web hỏi `/sync` mỗi 2,5 giây): đơn giản, chạy mọi nơi, tự phục hồi khi mất mạng, nhưng tốn yêu cầu và có độ trễ. **Heartbeat** (agent, 60 giây): vừa để biết máy sống vừa là đường **dự phòng** đưa lệnh. **WebSocket**: giữ một kết nối mở để máy chủ **đẩy** tin tức thì (lệnh khẩn, dưới 5 giây theo đề). Việc cần tức thì và do máy chủ khởi xướng dùng WebSocket; việc chấp nhận trễ vài giây và cần bền thì dùng polling. Có cả ba thì mất cái nào hệ thống vẫn chạy, chỉ chậm hơn.

### Câu 10. WebSocket hoạt động thế nào? Vì sao ở đây chỉ là "chuông"? [Đã làm]
**Đáp.** WebSocket bắt đầu bằng một yêu cầu **HTTP** có header `Upgrade: websocket` (kèm `Sec-WebSocket-Key`); máy chủ đồng ý bằng mã **101 Switching Protocols** (kèm `Sec-WebSocket-Accept`). Từ đó **cùng kết nối TCP** đó chuyển sang khung WebSocket, hai bên gửi tin bất cứ lúc nào. Địa chỉ dùng `ws://` hoặc `wss://` khi có TLS. Kênh `/ws/agent` chỉ gửi tin ngắn "có lệnh mới"; **dữ liệu và xác nhận vẫn đi qua HTTPS** có kiểm tra quyền. Ba lý do: (a) an toàn, kênh này mất hay bị giả cũng không làm sai chính sách; (b) bền, tin có thể mất nhưng lệnh đã nằm trong cơ sở dữ liệu; (c) đơn giản, kênh không cần hiểu nghiệp vụ. Máy đã thu hồi bị đóng kênh ngay (mã 4401).

### Câu 11. Nếu tin WebSocket bị mất thì sao? [Đã làm]
**Đáp.** Lệnh vẫn nằm trong bảng `commands` ở trạng thái `sent`, nên **heartbeat kế tiếp** (tối đa 60 giây) sẽ mang tới. Hệ quả: lệnh được giao theo kiểu **ít nhất một lần** (*at-least-once*), có thể tới lặp, nên agent phải chịu được lệnh đến hai lần: `store.was_applied` và `mark_applied` chặn việc cộng giờ lần nữa (test `test_a_command_is_never_applied_twice`). Agent nối lại kênh bằng cách lùi dần: đợi 3 giây, rồi gấp đôi mỗi lần thất bại, tối đa 60 giây (`chime.listen`). Test máy chủ: `test_commands_still_wait_in_the_database_when_the_device_is_not_connected`.

### Câu 12. Mất mạng thì agent làm gì? [Đã làm]
**Đáp.** Agent **tiếp tục đếm giờ** (cảm biến và bộ đếm không dùng mạng), vẫn áp dụng bản chính sách gần nhất lưu trong sổ tay SQLite, và đưa sự kiện vào **hàng đợi** (`outbox`). Khi có mạng, đồng bộ theo lô tối đa 500 sự kiện; chỉ xóa khỏi hàng đợi **sau khi gửi xong**. Thử lại lùi theo cấp số nhân: `min(60, 5 × 2^lần_lỗi)` giây. Test: `test_offline_agent_keeps_counting_and_catches_up_later`, `test_failed_upload_keeps_the_events_and_resends_the_same_ids`. Chưa thử mất mạng nhiều giờ bằng tay (nên làm ở mục M5 của báo cáo kỹ thuật mạng).

### Câu 13. Khóa chống trùng (idempotency key) là gì, vì sao cần? [Đã làm]
**Đáp.** Khi mạng đứt giữa lúc gửi một lô, agent **không biết** máy chủ đã nhận lô chưa nên phải **gửi lại**. Nếu máy chủ cộng lại thì số phút bị đếm hai lần. Giải pháp: mỗi sự kiện mang một mã do **chính agent đặt** (`client_event_id`); máy chủ có ràng buộc duy nhất `(device_id, client_event_id)` (`uq_usage_dedupe`), gặp mã đã có thì bỏ qua và tính vào "trùng". Gửi một lô 5 lần cho kết quả y như gửi 1 lần: tính chất **lũy đẳng**. Việc chuyển phút sang hàng đợi và đánh dấu "đã báo" nằm trong **một giao dịch** (`store.report`) nên mất điện giữa chừng cũng không mất phút nào hay báo trùng. Test: `test_ingest_dedupes_resent_batches_and_ignores_bad_timestamps`, e2e `test_minutes_reach_the_parents_dashboard_and_are_never_counted_twice`.

### Câu 14. "Xóa trước, gửi sau" nghĩa là gì? [Đã làm]
**Đáp.** Khi phụ huynh bấm "Xóa toàn bộ dữ liệu", máy chủ xóa ngay, rồi gửi lệnh `delete-data` xuống máy trẻ. Nếu agent **gửi nốt** những phút còn trong hàng đợi trước khi xóa thì dữ liệu cũ **sống lại** trên máy chủ. Vì vậy agent xử lý lệnh xóa **ngay sau heartbeat và trước bước gửi sự kiện**. Test: `test_delete_data_wipes_local_data_before_anything_is_uploaded` và e2e `test_deleting_all_data_beats_minutes_that_were_still_waiting_to_be_sent`.

### Câu 15. Chính sách có số phiên bản và ETag: 304 hoạt động thế nào? [Đã làm]
**Đáp.** Mỗi lần phụ huynh lưu chính sách có thay đổi, `Policy.version` tăng. Agent tải `GET /policy/agent` kèm `If-None-Match: "<số bản>"`. Nếu chưa đổi, máy chủ trả **304 Not Modified** với thân rỗng, rất nhẹ (`routers/policy.py`, test `test_agent_policy_supports_etag_so_unchanged_policy_is_not_downloaded_again`). **Chưa làm:** ký bản chính sách bằng HMAC, nên agent **chưa thể phát hiện** chính sách bị sửa trong sổ tay (xem câu 70).

### Câu 16. Chính sách hết hạn: nên fail-open hay fail-closed? Nhóm chọn gì? [Thiết kế]
**Đáp.** Đề bắt nhóm tự quyết và bảo vệ lựa chọn. **Fail-closed** (khóa khi mất kết nối quá N ngày) bảo vệ chặt nhưng **khóa trẻ ra khỏi máy chỉ vì máy chủ hỏng hay nhà mất mạng**, gây hại và đi ngược tinh thần đồng hành. **Fail-open** (mở hết) thì quá dễ lách (rút dây mạng là hết quản lý). Đề xuất của nhóm: **fail-open có điều kiện**: giữ nguyên bản chính sách cuối **tối đa N = 7 ngày** (quota và lịch là cục bộ, không cần máy chủ), sau đó chuyển sang **chỉ nhắc** và hiện thông báo rõ cho trẻ "đã N ngày chưa kết nối máy chủ"; **Đã làm từ 21/11/2026** (`AgentConfig.policy_grace_days = 7`, `Agent.policy_expired`): mốc là lần cuối đồng bộ được, tính theo giờ thật nên chỉnh đồng hồ tới lúc agent đang chạy không làm hết hạn sớm; lệnh "Khóa ngay" của phụ huynh và chính sách bị sửa tay vẫn khóa sau 7 ngày. Chưa làm phần báo riêng cho phụ huynh khi nối lại (phụ huynh đã thấy máy "Ngoại tuyến" và giờ dùng được gửi bù).

### Câu 17. Vì sao agent gọi ra, không để máy chủ gọi vào? [Lý thuyết]
**Đáp.** Máy trẻ thường nằm **sau NAT** của router nhà: nó ra ngoài được nhưng gói **không mời** từ ngoài vào bị router loại (không có mục tương ứng trong bảng NAT). Nên agent luôn là bên **chủ động mở kết nối** (heartbeat, WebSocket), và máy trẻ không phải mở cổng nào. Hệ quả: máy chủ không "ra lệnh" trực tiếp được mà phải qua kênh agent đã mở hoặc chờ heartbeat.

### Câu 18. Thứ tự áp dụng luật: vì sao hết quota xét trước khung giờ khóa? [Đã làm]
**Đáp.** `policy.evaluate` xét theo thứ tự: hết quota, rồi khung giờ khóa máy, rồi quy tắc theo ứng dụng, rồi nhắc. Hết quota được xét trước vì **lý do "đã hết giờ hôm nay" nói rõ hơn "đang giờ ngủ"** với trẻ (Quy định 4: trẻ phải biết lý do bị chặn). Khung khóa máy thắng quy tắc ứng dụng (test `test_device_lock_wins_over_app_rules`). Hàm là **hàm thuần**: không đọc giờ máy, không chạm mạng, nên thử được từng tình huống; và phản chiếu đúng quy tắc của web (`schedule.ts`, `selectors.ts`) để hai bên không hiểu khác nhau (workflow.md mục 7 ghi đây là điểm nên gom về một nguồn).

### Câu 19. Vì sao Tray không giữ token máy chủ? [Đã làm]
**Đáp.** Token là "chìa khóa" của cả máy. Chỉ **agent** giữ; Tray chỉ **hỏi agent**, agent hỏi máy chủ hộ. Khi agent chạy quyền SYSTEM (lát 4), tiến trình quyền thường của trẻ **không đọc được token**. Giao tiếp Tray và agent qua HTTP `127.0.0.1` kèm mã bí mật cục bộ (`local_api.py`), từ chối `Origin` lạ và `Host` lạ. Hiện agent chưa chạy SYSTEM nên token vẫn nằm ở `%LOCALAPPDATA%` đọc được (rủi ro đã ghi).

---

## C. Mạng máy tính nền tảng

### Câu 20. TCP khác UDP thế nào? HTTP và DNS chạy trên giao thức nào? [Lý thuyết]
**Đáp.** **TCP** hướng kết nối: bắt tay ba bước (SYN, SYN-ACK, ACK), bảo đảm byte tới **đủ, đúng thứ tự**, có điều khiển tắc nghẽn; **UDP** gửi từng gói rời, không bắt tay, không bảo đảm, nhưng nhẹ và nhanh. **HTTP và WebSocket chạy trên TCP** (cổng 80, 443, 8000). **DNS thường chạy trên UDP cổng 53** vì một câu hỏi và một câu trả lời nhỏ không đáng bắt tay; khi phản hồi lớn hoặc bị cắt (cờ TC) thì chuyển sang **TCP cổng 53**. Vì vậy một DNS proxy phải lắng nghe **cả UDP và TCP**.

### Câu 21. Socket là gì? Cổng là gì? `127.0.0.1` khác `0.0.0.0` thế nào? [Lý thuyết]
**Đáp.** Socket là "ổ cắm" để hai chương trình nói chuyện qua mạng, xác định bởi **cặp (địa chỉ IP, cổng)** ở mỗi đầu (cộng giao thức). Cổng là số 16 bit để phân biệt các dịch vụ trên cùng một máy (8000 API, 5173 web phát triển, 443 HTTPS, 53 DNS). `127.0.0.1` là địa chỉ **loopback**: gói **không rời máy**, không qua card mạng. `0.0.0.0` khi dùng để **lắng nghe** nghĩa là "mọi địa chỉ IPv4 của máy", tức cả từ LAN vào được. Cổng nội bộ của agent nghe `127.0.0.1` nên người ngoài mạng không gọi được; nhưng **mọi chương trình và trang web trên chính máy trẻ** vẫn gọi được, nên vẫn cần mã bí mật.

### Câu 22. Các mã trạng thái HTTP: dự án dùng mã nào ở đâu? 401 khác 403 thế nào? [Đã làm]
**Đáp.** 200 và 201 (thành công, đã tạo), 204 (không có nội dung, ví dụ đặt lại mật khẩu), **304** (chính sách chưa đổi), **401** (chưa đăng nhập, token sai hoặc hết hạn), **403** (máy đã bị thu hồi hoặc gỡ), 404 (không có, hoặc **không thuộc tài khoản này**: cố ý không phân biệt để không lộ sự tồn tại), **409** (xung đột: đã xử lý rồi, trùng yêu cầu, duyệt yêu cầu thu hồi), 410 (mã ghép nối hết hạn), 422 (dữ liệu sai hình dạng), **429** (quá nhiều yêu cầu, kèm `Retry-After`), 5xx (máy chủ lỗi). **401** nghĩa là "bạn là ai?" (không xác thực được); **403** nghĩa là "tôi biết bạn nhưng không cho phép". Agent dựa vào đó: 403 thì ngừng ghi và xóa dữ liệu; 401 thì coi như chưa ghép nối.

### Câu 23. TLS bắt tay thế nào, chứng chỉ để làm gì? [Lý thuyết]
**Đáp.** TLS làm ba việc: **mã hóa** (người ở giữa không đọc được), **toàn vẹn** (không sửa được giữa đường), **xác thực máy chủ** (đúng là máy chủ mình muốn nói chuyện). TLS 1.2 tóm tắt: máy khách gửi `ClientHello` (phiên bản, bộ mã hóa, số ngẫu nhiên, **SNI** là tên máy muốn gặp); máy chủ gửi chứng chỉ và tham số trao đổi khóa; máy khách **kiểm tra chứng chỉ** (chuỗi chữ ký dẫn tới một tổ chức gốc tin cậy, còn hạn, tên khớp); hai bên trao đổi khóa (ECDHE cho tính **bảo mật về sau**) rồi cùng suy ra khóa phiên; từ đó dữ liệu được mã hóa. TLS 1.3 rút gọn còn một vòng. Đề yêu cầu **TLS 1.2 trở lên**. Hiện TLS **cấu hình được** (cờ `--ssl-keyfile`, `--ssl-certfile` của Uvicorn, hoặc reverse proxy) chứ **không bật mặc định**.

### Câu 24. Trong mạng LAN dùng chứng chỉ tự ký thì sao? Ghim chứng chỉ là gì? [Một phần]
**Đáp.** Chứng chỉ tự ký không có tổ chức gốc nào bảo chứng nên trình duyệt cảnh báo; phải cài chứng chỉ vào máy hoặc **ghim**. **Ghim chứng chỉ** (*certificate pinning*) là agent **chỉ chấp nhận** đúng một chứng chỉ (hoặc đúng một khóa công khai, so mã băm SPKI SHA-256) đã biết trước, từ chối mọi cái khác kể cả cái do tổ chức gốc hợp lệ cấp. Nhờ vậy kẻ ở giữa có chứng chỉ "hợp lệ" giả mạo cũng không qua. Đề yêu cầu agent ghim và từ chối khi không khớp. **Hiện chưa làm**: `agent/api.py` dùng `httpx` kiểm tra theo kho chứng chỉ của hệ thống. Cách làm sau này: dựng `ssl.SSLContext` chỉ nạp chứng chỉ của nhóm (ghim theo CA) hoặc kiểm mã băm sau bắt tay, truyền cho `httpx` qua `verify=`; nhớ giữ khóa dự phòng để thay chứng chỉ.

### Câu 25. CORS là gì? Vì sao phải mở web bằng `localhost` chứ không phải `127.0.0.1`? [Đã làm]
**Đáp.** Trình duyệt có luật **cùng nguồn gốc** (*same-origin policy*): nguồn gốc là bộ ba giao thức, tên miền, cổng. Web ở `http://localhost:5173` gọi API ở `http://127.0.0.1:8000` là **khác nguồn gốc** nên trình duyệt mặc định không cho trang đọc phản hồi. **CORS** là cơ chế để máy chủ nói "tôi cho phép nguồn gốc này": với yêu cầu có `Authorization` hoặc JSON, trình duyệt gửi trước một yêu cầu **preflight** bằng `OPTIONS`, máy chủ đáp các header `Access-Control-Allow-*` (`CORSMiddleware` trong `main.py`, danh sách ở `OGK_CORS_ORIGINS`, mặc định chỉ `http://localhost:5173`). Vì mặc định chỉ cho `localhost`, mở bằng `127.0.0.1` thì bị chặn. **Lưu ý:** CORS do **trình duyệt** áp dụng; nó không bảo vệ khỏi chương trình không phải trình duyệt (như agent hay `curl`). Vì dùng Bearer chứ không cookie nên `allow_credentials=False`.

### Câu 26. CSRF khác XSS thế nào? Vì sao dùng Bearer trong header mà không dùng cookie? [Một phần]
**Đáp.** **CSRF**: trang độc khiến trình duyệt của bạn gửi yêu cầu tới trang thật, và trình duyệt **tự đính cookie** đăng nhập; chống bằng SameSite, token CSRF, kiểm `Origin`. **XSS**: kẻ xấu chèn được **mã chạy trong trang của mình**, đọc được mọi thứ trang đọc được, kể cả `localStorage`. Bearer trong header **không tự gắn** vào yêu cầu nên **miễn nhiễm CSRF**; đổi lại token nằm ở `localStorage` nên **XSS đánh cắp được token**. Cookie `HttpOnly` thì mã JavaScript không đọc được (chống XSS đọc token) nhưng lại kéo CSRF trở lại nên phải kèm `SameSite` và token CSRF. Đề yêu cầu cookie `HttpOnly, Secure, SameSite=Lax` cộng chống CSRF cộng hủy phiên phía máy chủ; nhóm **chưa làm** (xem `01`, mục F5.2). React tự thoát ký tự nên giảm XSS, nhưng chưa có CSP.

### Câu 27. REST là gì? Khi nào dùng PUT, POST, PATCH, DELETE? [Lý thuyết]
**Đáp.** REST: mỗi "thứ" (trẻ, thiết bị, yêu cầu, lệnh, chính sách) có một đường dẫn, **phương thức HTTP cho biết làm gì**. GET đọc; **POST** tạo hoặc thực hiện một việc (không lũy đẳng: gọi hai lần có thể tạo hai thứ); **PUT** thay toàn bộ (lưu chính sách: gọi hai lần cho cùng kết quả, **lũy đẳng**); **PATCH** sửa một phần (đổi tên trẻ); **DELETE** xóa (lũy đẳng). Tính lũy đẳng quan trọng khi thử lại sau khi đứt mạng. Dữ liệu là JSON UTF-8, khóa kiểu `camelCase` để khớp với web.

### Câu 28. NAT và tường lửa liên quan gì tới agent? [Lý thuyết]
**Đáp.** NAT cho nhiều máy trong nhà dùng chung một địa chỉ công cộng, bằng cách ghi nhớ "kết nối nào do máy nào mở". Gói đi vào không khớp mục nào thì bị loại. Tường lửa cũng thường cho ra tự do nhưng chặn vào. Vì vậy agent **mở kết nối ra** tới máy chủ trên cổng 443 hay 8443 (thường được phép đi ra) chứ không chờ máy chủ gọi vào. Nếu máy chủ ở **VPS** thì cần: tên miền trỏ tới nó, mở cổng HTTPS ở tường lửa, và có chứng chỉ.

### Câu 29. Vì sao WebSocket cần ping và pong? [Lý thuyết]
**Đáp.** Kết nối TCP rảnh có thể bị thiết bị trung gian **xóa khỏi bảng theo dõi** (router NAT, tường lửa) sau vài phút im lặng mà hai đầu không hay biết, nên lần gửi kế tiếp mất tin. Gửi **ping** định kỳ vừa giữ mục NAT còn sống vừa **phát hiện kết nối chết** (không có pong thì nối lại). Agent Python dùng ping và pong **mức giao thức** của thư viện `websockets` (mặc định khoảng 20 giây một lần); bản web mô phỏng gửi chữ `ping` mỗi 30 giây và máy chủ đáp `pong` (`agent_ws.py`).

### Câu 30. Lùi theo cấp số nhân (exponential backoff) là gì, vì sao dùng? [Đã làm]
**Đáp.** Khi thử lại sau lỗi, tăng thời gian chờ gấp đôi mỗi lần thất bại, có trần. Ở agent: `min(60, 5 × 2^lần_lỗi)` giây cho đồng bộ, và 3 giây gấp đôi đến 60 giây cho kênh chuông. Lý do: nếu máy chủ đang quá tải hay vừa khởi động, hàng nghìn agent cùng thử lại mỗi vài giây sẽ làm nó sập thêm. Lùi dần giảm tải và để hệ thống tự phục hồi. Khi thành công thì đặt lại về mức đầu.

### Câu 31. Giới hạn tần suất (rate limit) làm thế nào? Có điểm yếu gì? [Đã làm]
**Đáp.** Thuật toán **cửa sổ trượt**: với mỗi khóa (IP, tên đăng nhập) giữ hàng đợi các thời điểm gọi, bỏ những cái cũ hơn cửa sổ, cho phép nếu còn dưới giới hạn (`ratelimit.SlidingWindow`). Có ba chỗ dùng: 300 yêu cầu mỗi phút mỗi IP (middleware), đăng nhập sai (theo tên đăng nhập, 15 phút), nhập mã ghép nối (10 lần mỗi phút mỗi IP). **Điểm yếu:** (a) bộ đếm nằm trong RAM nên chỉ đúng khi chạy **một tiến trình**; (b) nếu đặt sau **reverse proxy**, mọi yêu cầu có cùng IP nguồn là IP của proxy nên chung một "xô", phải cấu hình tin tưởng header `X-Forwarded-For` (Uvicorn có `--proxy-headers`); (c) khóa theo tên đăng nhập cho phép kẻ xấu cố ý sai để **khóa tài khoản người khác**; (d) ngưỡng khóa là 5 lần sai trong 15 phút (đúng đề từ 17/11/2026); (e) khóa tính theo **chuỗi gõ vào**: cùng một tài khoản nhưng gõ tên đăng nhập hay số điện thoại là hai khóa khác nhau, kẻ xấu có thêm lượt thử.

### Câu 32. DNS rebinding là gì và cổng nội bộ chống thế nào? [Đã làm]
**Đáp.** Kẻ xấu đăng ký tên miền `evil.example` rồi cho nó trỏ về địa chỉ máy nạn nhân (`127.0.0.1`). Trình duyệt thấy trang và API cùng tên `evil.example` nên **cùng nguồn gốc** và cho trang gọi tới cổng nội bộ trên máy bạn. Cổng chống bằng: (1) **mã bí mật** bắt buộc; (2) kiểm tra header `Host` phải đúng `127.0.0.1` (với rebinding, `Host` là `evil.example`); (3) **từ chối mọi yêu cầu có `Origin`** (trình duyệt luôn gắn khi trang web gọi sang). Test: `test_a_foreign_host_name_is_refused_against_dns_rebinding`, `test_a_web_page_cannot_call_even_with_the_secret`.

### Câu 33. Traffic tới `127.0.0.1` có ra khỏi máy hay bị nghe lén không? [Lý thuyết]
**Đáp.** Gói loopback **không đi qua card mạng**, nên người trên mạng không nghe được. Nhưng **các tiến trình khác trên cùng máy** vẫn kết nối được cổng (và có thể bắt gói loopback nếu có quyền), nên bảo vệ bằng mã bí mật chứ không dựa vào "nội bộ thì an toàn". Muốn bắt gói loopback bằng Wireshark trên Windows cần Npcap (có card "Npcap Loopback Adapter").

---

## D. DNS, DNS proxy và các cách vượt

> Trọng tâm "kỹ thuật hệ thống và mạng" của đề. **Agent hiện chưa có DNS proxy**: phần này là **[Thiết kế]** và **[Lý thuyết]**; chi tiết từng bước ở `workflow.md` mục 3.10 và 3.11 và báo cáo kỹ thuật mạng.

### Câu 34. DNS là gì? Quá trình phân giải từ trình duyệt tới địa chỉ IP diễn ra thế nào? [Lý thuyết]
**Đáp.** DNS đổi **tên miền sang địa chỉ IP**. Trình duyệt xem bộ đệm của mình, rồi nhờ hệ điều hành: Windows xem tệp `hosts`, bộ đệm của dịch vụ DNS Client, rồi **stub resolver** (bộ phân giải "mỏng") gửi truy vấn tới **máy chủ DNS đệ quy** đã cấu hình (của nhà mạng, hoặc `8.8.8.8`). Máy chủ đệ quy lần lượt hỏi **máy chủ gốc** (`.`) "ai quản `.com`?", rồi **máy chủ của miền cấp cao** (`.com`) "ai quản `example.com`?", rồi **máy chủ có thẩm quyền** của `example.com` để lấy bản ghi. Mỗi câu trả lời có **TTL** nên được lưu đệm ở mọi tầng.

### Câu 35. DNS proxy cục bộ là gì và làm gì? Vì sao đặt ở `127.0.0.1:53`? [Thiết kế]
**Đáp.** Là một chương trình của agent lắng nghe cổng **53** (cổng DNS chuẩn) trên địa chỉ **loopback**. Agent đặt DNS của card mạng thành `127.0.0.1` nên mọi truy vấn của máy đi qua nó. Với mỗi truy vấn, proxy **tra chính sách**: bị chặn thì tự trả lời (NXDOMAIN) và ghi sự kiện; không chặn thì **chuyển lên** máy chủ DNS thật rồi trả kết quả về. Đặt ở loopback vì chỉ máy này cần dùng nó, không lộ ra mạng; dùng cổng 53 vì hệ điều hành mặc định hỏi cổng 53. Nghe cổng dưới 1024 cần quyền cao (SYSTEM), một lý do nữa để chạy dịch vụ.

### Câu 36. Gói truy vấn và phản hồi DNS có gì bên trong? [Lý thuyết]
**Đáp.** Phần đầu 12 byte: **ID** 16 bit (ghép câu hỏi với câu trả lời), các cờ (**QR** 0 là hỏi, 1 là đáp; **RD** xin đệ quy; **RA**; **TC** bị cắt; **AA**), **RCODE** (0 thành công, 3 NXDOMAIN, 5 REFUSED, 2 SERVFAIL) và bốn bộ đếm (số câu hỏi, số câu trả lời, ...). Rồi phần **câu hỏi**: **QNAME** (các nhãn có byte độ dài đứng trước, ví dụ `3www11game-online7example0`), **QTYPE** (A là 1, AAAA là 28, CNAME là 5, HTTPS là 65), **QCLASS** (IN). Phần **câu trả lời** gồm các bản ghi (tên, loại, lớp, **TTL**, độ dài, dữ liệu). UDP cổ điển giới hạn 512 byte; **EDNS0** cho phép lớn hơn (thường khuyến nghị 1232 byte).

### Câu 37. Để chặn nên trả NXDOMAIN, REFUSED, hay địa chỉ `0.0.0.0`? [Thiết kế]
**Đáp.** **NXDOMAIN** ("tên này không tồn tại"): trình duyệt báo `ERR_NAME_NOT_RESOLVED` ngay, không có kết nối nào; nhược điểm là **bộ đệm âm** giữ kết quả (RFC 2308) nên mở lại hơi chậm. **Địa chỉ hố đen `0.0.0.0` và `::`**: kết nối tới đó hỏng nhanh; có thể trỏ về một trang giải thích cục bộ nhưng với HTTPS sẽ gặp **lỗi chứng chỉ**. **REFUSED** hay **SERVFAIL**: nhiều stub resolver coi là lỗi của máy chủ và **thử máy chủ DNS phụ** nên dễ bị vượt. Đề xuất: **NXDOMAIN**, kèm **thông báo ở Tray** để trẻ biết lý do (đề yêu cầu không im lặng), TTL ngắn, và trả lời nhất quán cho mọi loại bản ghi (A, AAAA, HTTPS) của tên đó.

### Câu 38. Chặn "toàn bộ tên miền con" làm thế nào? Lỗi `endsWith` là gì? [Một phần]
**Đáp.** Đề yêu cầu chặn cả `www.facebook.com`, `m.facebook.com` khi danh sách có `facebook.com`. Cách đúng: chuẩn hóa tên (chữ thường, bỏ dấu chấm cuối), rồi chặn nếu `tên == mục` **hoặc** `tên` kết thúc bằng `"." + mục` (**khớp theo ranh giới nhãn**). Lỗi phổ biến: chỉ dùng `endsWith(mục)` **không có dấu chấm**, làm `box.com` bị chặn nhầm khi danh sách có `x.com` (và `notpoki.com` khi chặn `poki.com`): đó là **dương tính giả**. Kết quả thật chạy bộ dữ liệu (`03-bo-du-lieu-kiem-thu.md`): **trước khi sửa**, hàm đối chiếu của web chỉ so khớp **chính xác** nên chặn đúng 30 trên 50 (tên miền con 0 trên 20); **đã sửa ngày 17/11/2026** (`selectors.isSameOrSubdomain`, chuẩn hóa bằng `normalizeDomain`) thì đạt 50 trên 50 và 0 chặn nhầm trên 40; `endsWith` thiếu dấu chấm chặn nhầm 3 trên 40 (`box.com`, `dropbox.com`, `notpoki.com`). Test: nhóm "khớp theo ranh giới nhãn" trong `selectors.test.ts`. **Còn lại:** DNS proxy của agent chưa có (lát 5), nên đây mới là mô hình trên web; proxy sẽ dùng cùng thuật toán.

### Câu 39. TTL và bộ đệm: sau khi phụ huynh đổi chính sách, vì sao trang vẫn mở được? Xử lý thế nào? [Thiết kế]
**Đáp.** Câu trả lời cũ còn nằm trong **bộ đệm** ở nhiều tầng đến hết **TTL**: trình duyệt, dịch vụ DNS Client, và cả proxy. Thêm nữa, **kết nối TCP đã mở** không bị cắt khi DNS đổi. Xử lý: (1) proxy trả **TTL ngắn** (30 đến 60 giây); (2) khi chính sách đổi, agent **xóa bộ đệm DNS** của hệ điều hành (`ipconfig /flushdns` hoặc API tương đương) và bộ đệm của chính proxy; (3) khi phụ huynh **duyệt "Xin phép mở trang"** cũng phải xóa, vì **bộ đệm âm** giữ NXDOMAIN cũ; (4) chấp nhận rằng kết nối đã mở sẵn có thể sống thêm một lúc.

### Câu 40. UDP hay TCP trong DNS? Cờ TC, EDNS0 là gì? [Lý thuyết]
**Đáp.** Mặc định **UDP 53**; nếu phản hồi lớn hơn giới hạn (512 byte, hoặc kích thước EDNS0 máy khách quảng bá) thì máy chủ đặt cờ **TC (truncated)** và máy khách **hỏi lại bằng TCP 53**. **EDNS0** (bản ghi giả `OPT`) cho phép phản hồi lớn hơn và mang cờ như DNSSEC. DNS proxy tối thiểu cần: nghe cả UDP và TCP; chuyển tiếp đúng cờ TC; không làm hỏng EDNS0 (hoặc loại bỏ nhất quán).

### Câu 41. Vì sao phải chặn cả bản ghi AAAA và HTTPS chứ không chỉ A? [Thiết kế]
**Đáp.** Trình duyệt hỏi **A (IPv4)** và **AAAA (IPv6)** song song, và dùng cả hai (thuật toán "Happy Eyeballs": ai thành công trước thì dùng). Trình duyệt mới còn hỏi loại **HTTPS (65)**, có thể mang gợi ý địa chỉ và cấu hình ECH. Nếu proxy chỉ chặn `A` mà **để lọt** `AAAA` hay `HTTPS` của cùng tên thì trang vẫn mở bằng đường khác. Vì vậy quyết định chặn phải áp cho **tên miền**, trả lời nhất quán cho mọi `QTYPE`. Đây là một nhóm ca kiểm thử nên có (`03-bo-du-lieu-kiem-thu.md`, mục 5).

### Câu 42. SafeSearch cưỡng chế bằng DNS hoạt động ra sao? [Thiết kế]
**Đáp.** Các công cụ tìm kiếm công bố tên đặc biệt bắt buộc bật lọc: ví dụ Google dùng `forcesafesearch.google.com`, Bing dùng `strict.bing.com`, YouTube dùng `restrict.youtube.com`. DNS proxy khi nhận truy vấn `www.google.com` thì **trả bản ghi CNAME** trỏ sang `forcesafesearch.google.com` (kèm địa chỉ IP của tên đó, proxy tự hỏi thượng nguồn), nên trình duyệt kết nối tới máy chủ "chỉ có kết quả an toàn". Cách kiểm chứng đề yêu cầu: `nslookup www.google.com` phải hiện bí danh `forcesafesearch.google.com`; và mở trình duyệt thấy không tắt được SafeSearch. Hạn chế: chỉ đúng với các công cụ có công bố cơ chế này, và vô hiệu nếu DNS bị vượt.

### Câu 43. Đổi DNS sang 8.8.8.8 thì vẫn bị chặn không? (câu đề nêu thẳng) [Thiết kế]
**Đáp.** **Hiện chưa có DNS proxy nên chưa có gì để chặn hay vượt.** Về thiết kế: nếu chỉ có proxy ở `127.0.0.1`, đổi DNS của card mạng sang `8.8.8.8` làm stub resolver hỏi **thẳng** `8.8.8.8:53`, **vượt qua proxy**. Nhóm đề xuất ba lớp, rẻ đến đắt: (1) **quyền**: trên Windows đổi DNS card mạng cần **quyền quản trị**, trẻ ở nhóm Users thì không đổi được; (2) **chặn cổng 53 đi ra ngoài** bằng Windows Firewall hoặc WFP: loại UDP và TCP cổng 53 tới mọi địa chỉ **trừ** `127.0.0.1`, `::1` và tiến trình agent; (3) **canh cấu hình**: dịch vụ SYSTEM định kỳ kiểm DNS của mọi card, sai thì đặt lại và ghi sự kiện. Khi có lớp (2), đặt `8.8.8.8` làm truy vấn **hết thời gian chờ**: trẻ thấy mất mạng chứ không lách được. **Giới hạn phải nói thẳng:** DNS-over-HTTPS trong trình duyệt (cổng 443), VPN, địa chỉ IP trực tiếp, Safe Mode và tài khoản quản trị vẫn qua được. Kết luận: lọc DNS là **nâng chi phí**, không phải ranh giới an ninh; Giờ Xanh dựa trên đồng thuận. **Đo thật (báo cáo mạng, M3.1):** một tiến trình không quyền quản trị mở khóa registry `Tcpip\Parameters` để ghi thì bị từ chối (`PermissionError`), nhưng một ứng dụng tự gửi UDP cổng 53 thẳng tới 1.1.1.1 và 9.9.9.9 vẫn nhận phản hồi (36,6 và 42,6 ms) mà không cần quyền gì: vì vậy lớp (2), chặn cổng 53, là cần thiết.

### Câu 44. DNS-over-HTTPS (DoH) là gì? Vì sao vượt được DNS proxy? Đối phó thế nào? [Lý thuyết và thiết kế]
**Đáp.** DoH (RFC 8484) gói câu hỏi DNS trong **HTTPS** (cổng 443) tới một máy chủ như `https://dns.google/dns-query`, nên **hòa lẫn với lưu lượng web** và không dùng cổng 53; trình duyệt (Chrome, Edge, Firefox) có thể bật nó và bỏ qua DNS của hệ điều hành, tức bỏ qua proxy. Đối phó (đề: NÊN CÓ): (1) **chặn tên miền của các máy chủ DoH phổ biến** (danh sách `doh-diem-cuoi.csv`); (2) trả **`NXDOMAIN` cho tên canary** `use-application-dns.net`: Firefox hiểu "mạng này có bộ lọc" và tự tắt DoH mặc định; (3) **chính sách trình duyệt** tắt DoH (khóa `DnsOverHttpsMode` cho Chrome và Edge, do dịch vụ SYSTEM đặt). Còn lại: máy chủ DoH lạ và địa chỉ IP trực tiếp (ví dụ `1.1.1.1:443`). Khi DNS của máy là `127.0.0.1` (không phải nhà cung cấp quen biết), chế độ "tự động" của Chrome thường không tự nâng cấp lên DoH; nhưng người dùng tự chọn nhà cung cấp trong cài đặt thì có. **Đo thật (M3.2):** một tiến trình thường gọi `https://1.1.1.1/dns-query` nhận HTTP 200 kèm 2 địa chỉ trong 145,6 ms, không có gói nào ở cổng 53.

### Câu 45. DNS-over-TLS, VPN, truy cập bằng IP, tệp `hosts` có vượt được không? [Lý thuyết]
**Đáp.** **DoT** dùng TLS trên cổng **853**: chặn TCP 853 đi ra; ít trình duyệt dùng. **VPN, proxy công cộng, Tor**: toàn bộ lưu lượng (kể cả DNS) vào đường hầm mã hóa, **ở tầng mạng không chặn triệt để được**; chỉ ghi nhận cài đặt phần mềm hay card mạng ảo mới. **Truy cập bằng địa chỉ IP** không qua DNS: chặn theo IP bằng WFP, nhưng IP của một miền đổi liên tục. **Tệp `hosts`** của chính trẻ không giúp trẻ vượt (nó chỉ ánh xạ thêm), nhưng quản trị viên sửa được để ánh xạ tên về địa chỉ thật, vượt bộ lọc nếu DNS proxy không kiểm tra: cũng cần quyền quản trị. **Đo thật (M3.3, M3.5):** TLS 1.3 tới `1.1.1.1:853` nhận phản hồi DNS trong 221,0 ms; sau một lần phân giải, vào `www.python.org` thẳng bằng địa chỉ IP nhận HTTP 200 trong 186,3 ms mà không cần thêm truy vấn DNS nào.

### Câu 46. Vì sao chặn bằng DNS chỉ là "nâng chi phí", không phải an ninh tuyệt đối? [Lý thuyết]
**Đáp.** Vì (a) DNS chỉ biết **tên máy**, không biết đường dẫn hay nội dung: tên máy phục vụ cả nội dung tốt lẫn xấu thì chặn cả hai; (b) có nhiều đường **không qua DNS** (DoH, VPN, IP, ...); (c) bộ đệm và kết nối đã mở làm đổi chính sách có độ trễ; (d) người dùng có quyền quản trị thì tắt được. Giờ Xanh được thiết kế **dựa trên đồng thuận**: mục tiêu là làm việc lách **mất công và để lại dấu vết** cho phụ huynh, không phải ngăn tuyệt đối. Đây cũng là lý do đề yêu cầu bảng M3 "chấp nhận rủi ro" cho từng đường vòng.

### Câu 47. So sánh tệp hosts, DNS proxy, proxy HTTP(S), bộ lọc WFP (bảng M2). Vì sao chọn DNS proxy? [Thiết kế]
**Đáp.** Năm tiêu chí của đề:

| Phương án | Độ chính xác | Chặn HTTPS | Chi phí | Khả năng bị vượt | Hiệu năng |
|---|---|---|---|---|---|
| Tệp `hosts` | Thấp: tên chính xác, không có tên miền con | Có (theo tên) | Rất thấp | Rất dễ (quản trị sửa) | Chậm khi danh sách lớn |
| **DNS proxy cục bộ** | **Cao ở mức tên, có tên miền con** | **Có (theo tên, không thấy đường dẫn)** | **Trung bình** | **Trung bình** (DoH, đổi DNS, VPN) | **Thấp** (thêm ít mili giây) |
| Proxy HTTP(S) | Cao nhất với HTTP (theo đường dẫn); với HTTPS chỉ theo tên trừ khi "giả chứng chỉ" | Chỉ theo tên, hoặc đầy đủ nếu cài chứng chỉ gốc (xâm phạm riêng tư) | Cao | Trung bình (ứng dụng không biết proxy) | Trung bình (mọi lưu lượng đi qua) |
| Bộ lọc WFP | Theo IP, cổng, tiến trình; không biết tên | Có (theo IP) | Cao (API hoặc trình điều khiển, quyền quản trị) | Thấp đến trung bình | Rất thấp (ở nhân) |

Chọn **DNS proxy** vì cân bằng tốt nhất: chặn theo **tên và toàn bộ tên miền con**, hoạt động với **HTTPS mà không giải mã** (không xâm phạm riêng tư, hợp Quy định 4), chi phí vừa phải, và cho **ghi nhận tên miền** (sự kiện `domain_query`) phục vụ báo cáo. Điểm yếu được bù bằng chặn cổng 53 và đối phó DoH (câu 43 và 44). **Số đo kèm theo (M2, M4):** trên bộ 90 tên miền, khớp chính xác kiểu `hosts` chặn đúng 30/50, khớp theo ranh giới nhãn kiểu DNS proxy chặn đúng 50/50 và không chặn nhầm tên nào trong 40 tên cần cho phép; một chặng proxy viết bằng Python (nguyên mẫu) thêm khoảng 0,5 ms (p50) mỗi truy vấn trên loopback.

### Câu 48. SNI và ECH là gì, có ảnh hưởng chặn bằng DNS không? [Lý thuyết]
**Đáp.** **SNI** (Server Name Indication) là trường **không mã hóa** trong `ClientHello` của TLS cho biết tên máy muốn gặp; nhờ đó thiết bị mạng lọc được theo tên mà không giải mã. **ECH** (Encrypted Client Hello) che trường này. Chặn bằng DNS **không bị ảnh hưởng** vì DNS xảy ra **trước** TLS: không có địa chỉ IP thì không có kết nối. Với ECH, cấu hình được phát qua bản ghi `HTTPS` của DNS, nên DNS proxy cũng nên xử lý loại `HTTPS` (câu 41).

### Câu 49. DNS proxy gây thêm độ trễ bao nhiêu? Đo p50 và p95 thế nào? [Lý thuyết và thiết kế]
**Đáp.** Truy vấn không bị chặn đi thêm một chặng loopback (rất nhanh) và nếu trúng **bộ đệm** của proxy thì còn nhanh hơn không có proxy; nếu không trúng thì cộng thêm thời gian hỏi thượng nguồn. Phương pháp đề yêu cầu: **≥30 mẫu** cho mỗi phép đo, có và không có agent; chạy cùng tên miền, xóa bộ đệm giữa các lần để đo "lạnh", đo riêng "ấm". **p50** (trung vị) là giá trị mà 50% mẫu nhỏ hơn hoặc bằng; **p95** là giá trị mà 95% mẫu nhỏ hơn hoặc bằng, cho biết **đuôi chậm**. **Đo thật trên nguyên mẫu (M4.2; không phải proxy của agent):** 180 truy vấn mỗi đường, hỏi thẳng 8.8.8.8 có p50 52,5 ms và p95 198,6 ms; qua nguyên mẫu p50 53,3 ms và p95 124,0 ms (p95 trên mạng thật dao động từ 74 đến 199 ms giữa các lần chạy nên không so sánh chắc chắn được); riêng một chặng proxy trên loopback thêm 0,53 ms (p50) và 0,81 ms (p95), còn tên bị chặn trả lời trong 0,19 ms. Khi có DNS proxy thật, đo lại bằng cùng phương pháp.

### Câu 50. Agent bị kết thúc trong lúc DNS đang trỏ `127.0.0.1` thì sao? [Thiết kế]
**Đáp.** Không còn ai nghe cổng 53 nên **mọi phân giải tên thất bại**: máy "mất mạng" theo nghĩa tên miền (kết nối bằng IP vẫn chạy). Tức là hệ thống tự "đóng" (*fail-closed*), trẻ sẽ thấy ngay và phải khởi động lại hoặc gỡ. Biện pháp: Windows **Service Recovery Options** tự khởi động lại dịch vụ sau vài giây (đề: dịch vụ chạy SYSTEM và dùng cơ chế này); và nên có cơ chế an toàn để khi dịch vụ **dừng có chủ đích** (gỡ, thu hồi) thì **trả DNS về cấu hình cũ**, nếu không trẻ bị mất mạng vì chính việc gỡ. Điều này liên quan trực tiếp đến Quy định 4: gỡ phải gỡ sạch.

### Câu 51. Bắt gói bằng Wireshark để chứng minh luồng DNS: làm thế nào? [Lý thuyết]
**Đáp.** Cài Wireshark kèm **Npcap** (để bắt loopback). Chọn card "Adapter for loopback traffic capture", đặt bộ lọc hiển thị `udp.port == 53` (hoặc `dns`). Chạy `nslookup www.game-online.example 127.0.0.1`. Thấy hai gói: **truy vấn** (QR=0, loại A, tên cần hỏi, ID) và **phản hồi** (QR=1, **RCODE=3 NXDOMAIN**, cùng ID). Chụp màn hình cho M1. Khi chưa có DNS proxy, báo cáo có **nhật ký gói tin của nguyên mẫu** (giải mã từng byte, đo trên loopback) và một phiên trao đổi thật với 8.8.8.8 làm mốc; **chưa có ảnh Wireshark** vì cần quyền quản trị, nhóm tự chụp theo năm bước ở M1.3 của báo cáo mạng. Windows còn có công cụ có sẵn `pktmon` (cần quyền quản trị), tcpdump không có sẵn trên Windows.

### Câu 52. Chặn ứng dụng khác chặn website thế nào? Hai cơ chế có liên hệ gì? [Một phần]
**Đáp.** Chặn **ứng dụng** làm ở máy: nhận biết tiến trình (tên chương trình, và theo đề là SHA-256 tệp thực thi) rồi **kết thúc** nó. Chặn **website** làm ở tầng DNS. Hai cơ chế độc lập nhưng cùng một chính sách: ứng dụng có nhóm và quy tắc cho phép, giới hạn, chặn; tên miền có danh sách chặn hoặc chỉ cho phép. Một ứng dụng bị chặn vẫn có thể mở trang của nó bằng trình duyệt, và ngược lại, nên cần cả hai. Hiện chỉ có **quyết định** (`policy.evaluate`) và giải thích lý do; **chưa có** thao tác kết thúc tiến trình hay DNS proxy.

---

## E. Hệ thống Windows

### Câu 53. Windows Service là gì? Session 0 là gì? Vì sao Tray phải tách riêng? [Lý thuyết và thiết kế]
**Đáp.** Dịch vụ Windows là chương trình chạy nền do **Service Control Manager (SCM)** quản lý, khởi động cùng máy, có thể chạy dưới tài khoản **LocalSystem** (quyền cao nhất cục bộ). Từ Windows Vista, dịch vụ chạy trong **session 0**, **cô lập** với phiên đăng nhập của người dùng: dịch vụ **không hiện được cửa sổ cho người dùng** và **không thấy cửa sổ trước nhất của họ**. Vì vậy cảm biến "ứng dụng nào đang mở" và giao diện (biểu tượng, thông báo) phải nằm trong tiến trình **Tray ở phiên của trẻ**, rồi báo về dịch vụ (named pipe hoặc HTTP `127.0.0.1` có mã). Hiện agent là **một tiến trình dòng lệnh** chưa phải dịch vụ; `sensors/windows.py` ghi chú rủi ro này cho lát 4.

### Câu 54. Tray và dịch vụ giao tiếp bằng named pipe hay HTTP localhost? Nhóm chọn gì? [Một phần]
**Đáp.** Đề cho phép cả hai. **Named pipe** (`\\.\pipe\...`): chỉ chương trình trên máy mở được, đặt được **ACL** (chỉ người dùng đang đăng nhập và SYSTEM), **không có bề mặt tấn công từ trình duyệt** (trang web không mở được pipe). **HTTP loopback**: dễ làm, dễ test, nhưng trang web trên máy gọi được nên phải thêm mã bí mật, kiểm `Origin` và `Host`. Nhóm đã chọn **HTTP trên `127.0.0.1` kèm mã bí mật** cho lát 2 (`local_api.py`, tự viết bằng asyncio, có test). Chuyển sang named pipe là việc có thể làm ở lát 4 để giảm bề mặt tấn công.

### Câu 55. Vì sao dữ liệu agent phải nằm ở ProgramData với ACL và dùng DPAPI? [Thiết kế]
**Đáp.** `%LOCALAPPDATA%` thuộc về tài khoản của trẻ, trẻ **đọc và sửa được** sổ tay (xóa số phút đã dùng, tăng quota, lấy token). **`C:\ProgramData\OGK`** với **ACL** chỉ cho SYSTEM và Administrators ghi (người dùng thường chỉ đọc nếu cần) làm trẻ không sửa được khi ở nhóm Users. **DPAPI** (`CryptProtectData`) mã hóa bí mật bằng khóa gắn với máy hoặc người dùng do Windows quản lý, nên khóa không phải để trong mã hay biến môi trường (đề F5: "khóa lấy từ biến môi trường hoặc DPAPI, không hardcode"). **Hiện chưa làm**; đã ghi là rủi ro trong `agent/README.md`.

### Câu 56. Service Recovery Options là gì? [Lý thuyết]
**Đáp.** SCM cho cấu hình **hành động khi dịch vụ chết**: lần thất bại thứ nhất, hai, ba có thể là "khởi động lại dịch vụ" sau vài giây, hoặc chạy chương trình, hoặc khởi động lại máy; kèm thời gian đặt lại bộ đếm. Cấu hình bằng `sc failure` hoặc qua hộp thoại Services. Đề dùng nó để agent **tự sống lại** khi bị kết thúc. Lưu ý cân bằng với Quy định 4: cơ chế này không được dùng để **chống gỡ**; trẻ vẫn gỡ app hợp pháp (dừng có chủ đích không kích hoạt khởi động lại).

### Câu 57. Làm sao agent biết ứng dụng nào đang mở và trẻ có đang thao tác không? [Đã làm]
**Đáp.** Bằng Win32 API qua `ctypes` (không cài thêm gì): `GetForegroundWindow` lấy cửa sổ trước nhất, `GetWindowThreadProcessId` lấy mã tiến trình, `OpenProcess` với quyền tối thiểu `PROCESS_QUERY_LIMITED_INFORMATION`, rồi `QueryFullProcessImageNameW` lấy đường dẫn tệp; chỉ giữ **tên chương trình viết thường**, **không đọc tiêu đề cửa sổ**. "Rảnh tay" dùng `GetLastInputInfo` (thời điểm đầu vào cuối) so với `GetTickCount`. Cả hai là bộ đếm **32 bit mili giây quay vòng sau khoảng 49,7 ngày**, nên phép trừ cắt về 32 bit (`& 0xFFFFFFFF`). Quá 300 giây không thao tác thì không tính giờ. Hạn chế: ứng dụng kiểu Store (UWP) hiện dưới tên `applicationframehost`, và trẻ khóa máy rồi bỏ đi thì tối đa 5 phút vẫn tính.

### Câu 58. Chặn ứng dụng thật sự: kết thúc tiến trình thế nào? SHA-256 tệp thực thi để làm gì? [Thiết kế]
**Đáp.** Kết thúc tiến trình: nên **thử đóng êm trước** (gửi `WM_CLOSE` để ứng dụng kịp lưu), đợi một khoảng ân hạn (đề: 60 giây), rồi `TerminateProcess` nếu còn; và **hiện cửa sổ giải thích lý do** (đề: không im lặng). **SHA-256 của tệp thực thi** (đọc tệp theo khối, nhớ theo đường dẫn cộng kích thước cộng thời gian sửa để khỏi băm lại) làm cho việc nhận diện dựa trên **nội dung**, không dựa tên: đổi `notepad.exe` thành `game.exe` vẫn nhận ra. Hạn chế: ứng dụng **cập nhật** thì mã băm đổi (Chrome cập nhật thường xuyên), nên danh sách theo mã băm dễ cũ; bền hơn là kết hợp tên, mã băm và **chữ ký số** (nhà phát hành, qua Authenticode). **Hiện chưa làm**: nhận diện chỉ theo tên.

### Câu 59. Khóa máy thật làm thế nào? [Thiết kế]
**Đáp.** Hàm `LockWorkStation` của `user32` khóa phiên đang hoạt động (trẻ phải nhập lại mật khẩu), phải gọi **trong phiên của trẻ** (nên là Tray hoặc một tiến trình phụ chạy trong phiên đó theo lệnh của dịch vụ). Có ba mức: khóa ngay, cảnh báo 10/5/1 phút rồi **ân hạn 60 giây** rồi khóa, và giữ máy khóa tới khi hết quy tắc. Để đáp ứng "khóa trong 5 giây" khi ra ngoài khung giờ cho phép, chu kỳ lấy mẫu phải **≤ 5 giây** hoặc dùng bộ hẹn giờ tới đúng mốc đổi khung (hiện mặc định 10 giây).

### Câu 60. Đồng hồ đơn điệu khác đồng hồ tường thế nào? Chống chỉnh giờ ra sao? [Một phần]
**Đáp.** **Đồng hồ tường** (`datetime.now`) là giờ hệ thống: người dùng đổi được, NTP có thể nhảy. **Đồng hồ đơn điệu** (`time.monotonic`) chỉ đi tới từ một mốc tùy ý và **không bị đổi giờ ảnh hưởng**: dùng để đo khoảng thời gian trôi qua. **Đã làm:** `agent._sample_loop` đo thời gian trôi qua bằng `time.monotonic`, nên lùi giờ không cộng hay trừ phút đang đếm. **Chưa làm:** (1) phát hiện **nhảy giờ**: so `Δ giờ tường` với `Δ đơn điệu` giữa hai lần lấy mẫu, lệch quá ngưỡng (ví dụ 30 giây) thì ghi sự kiện cảnh báo; (2) **đối chiếu giờ máy chủ** ở mỗi heartbeat (máy chủ đã trả `serverTime`): độ lệch ước lượng `server_time + RTT/2 - giờ_máy` (kiểu Cristian), vượt ngưỡng (ví dụ 60 giây cảnh báo, vài phút thì dùng giờ máy chủ để tính "hôm nay"); (3) ngày hiện tại vẫn theo giờ tường nên đẩy đồng hồ qua nửa đêm là có quota mới. Đây là yêu cầu M6 của đề. **Thử thật (M6.2):** với mã hiện có (hàm lấy giờ của `Clock` được thay, không đổi giờ thật của máy), đổi đồng hồ sang sáng hôm sau làm "đã dùng hôm nay" từ 60 phút về 0 và máy được dùng lại; lùi đồng hồ khỏi khung ngủ 21:00 đến 07:00 thì máy được mở (mối đe dọa T06). **Số đo nền:** hiệu giữa đồng hồ tường và đồng hồ đơn điệu mỗi giây có p95 1,32 ms; đồng hồ máy thử chậm hơn giờ NTP khoảng 1,02 giây; vì vậy ngưỡng nhảy giờ đề xuất là 5 giây và ngưỡng cảnh báo 60 giây. Máy chủ đã trả `serverTime` ở mỗi heartbeat (có ví dụ thật trong báo cáo), agent chưa dùng.

### Câu 61. Vì sao tài khoản Windows của trẻ phải là người dùng thường? [Lý thuyết]
**Đáp.** Quản trị viên **tắt được mọi thứ**: dừng hay gỡ dịch vụ, sửa DNS, sửa quy tắc tường lửa, sửa thư mục ProgramData, đổi giờ. Mọi biện pháp cục bộ đều **giả định trẻ là người dùng thường** (đề F5: "tài khoản của trẻ không thuộc nhóm Administrators"). Hướng dẫn cài đặt phải nói rõ điều này; agent có thể **cảnh báo** (không dừng) nếu thấy tiến trình đang chạy dưới tài khoản quản trị. Kể cả vậy, cài và gỡ hợp pháp vẫn cần quyền của người cài.

### Câu 62. UWP, ApplicationFrameHost, ứng dụng nhiều tiến trình: gặp vấn đề gì khi nhận diện? [Lý thuyết]
**Đáp.** Ứng dụng kiểu Store chạy trong khung `ApplicationFrameHost.exe`, nên cửa sổ trước nhất trả về tiến trình khung chứ không phải ứng dụng thật: cần đọc **tiến trình con** của khung. Trình duyệt dùng **nhiều tiến trình** (cửa sổ, GPU, tiện ích) và kết thúc một tiến trình có thể không đóng cả trình duyệt; phải kết thúc **cả cây tiến trình**. Ứng dụng có thể **tự cập nhật** hoặc có **trình khởi chạy** riêng (launcher): quy tắc cần xét cả hai. Đây là lý do `agent/README.md` ghi "tên ứng dụng UWP" như rủi ro đã biết.

---

## F. Bảo mật

### Câu 63. Mật khẩu lưu thế nào? scrypt là gì, tham số ra sao? [Đã làm]
**Đáp.** Không lưu mật khẩu mà lưu **bản băm** `scrypt$muối$băm` (`security.hash_password`). **scrypt** là hàm băm mật khẩu **cố ý chậm và tốn bộ nhớ** để kẻ đoán mò khó thử hàng loạt bằng GPU. Tham số: `N = 2^14` (chi phí CPU và bộ nhớ), `r = 8` (kích thước khối), `p = 1` (song song); bộ nhớ cỡ `128 × N × r` byte, tức khoảng **16 MiB**. **Muối** ngẫu nhiên 16 byte riêng cho mỗi tài khoản nên hai mật khẩu giống nhau ra hai bản băm khác nhau và bảng băm dựng sẵn vô dụng. Không dùng SHA-256 trơn vì quá nhanh (hàng tỉ lần thử mỗi giây). **Thành thật:** khuyến nghị hiện hành thường cao hơn (OWASP gợi ý `N = 2^17`, khoảng 128 MiB); tham số của nhóm yếu hơn, nâng được và cần đặt `maxmem` khi dùng `hashlib.scrypt`.

### Câu 64. Vì sao so sánh mật khẩu "thời gian không đổi" và băm giả khi không có tài khoản? [Đã làm]
**Đáp.** Nếu so sánh dừng ở byte sai đầu tiên, thời gian phản hồi **tiết lộ** bao nhiêu byte đã đúng (tấn công đo thời gian). `hmac.compare_digest` so sánh trong thời gian không phụ thuộc nội dung. Khi **không có tài khoản**, máy chủ vẫn băm một lần giả để thời gian phản hồi giống "có tài khoản nhưng sai mật khẩu": người ngoài không phân biệt được hai trường hợp qua độ trễ. Thông điệp lỗi cũng **chỉ một câu** ("Thông tin đăng nhập không đúng") và "quên mật khẩu" luôn trả cùng một thông điệp, để không lộ **ai có tài khoản** (chống dò tên đăng nhập).

### Câu 65. JWT là gì, HS256 là gì, `token_epoch` để làm gì? [Đã làm]
**Đáp.** **JWT** là một chuỗi gồm ba phần nối bằng dấu chấm: phần đầu (thuật toán), phần nội dung (`sub` là mã tài khoản, `epoch`, `iat`, `exp`) và **chữ ký**. **HS256** là HMAC-SHA256 với **khóa bí mật chung** của máy chủ: máy chủ không cần lưu token, mỗi lần nhận thì tính lại chữ ký, khớp thì nội dung đáng tin. Mã giải mã **ghim** `algorithms=["HS256"]` để chặn các tấn công đổi thuật toán (`alg: none`). Hạn `exp` tự kiểm bằng đồng hồ của ứng dụng (để test tua giờ được). `token_epoch` là số đếm của tài khoản, tăng mỗi khi đổi mật khẩu; token mang số lúc cấp, **số không còn khớp thì mất hiệu lực**: đổi mật khẩu là đăng xuất mọi phiên cũ mà không cần danh sách đen. **Hạn chế:** không hủy được từng phiên riêng lẻ, đăng xuất chỉ xóa token ở trình duyệt.

### Câu 66. Token lưu ở `localStorage` có rủi ro gì? Cách an toàn hơn? [Một phần]
**Đáp.** Mã JavaScript chạy được trong trang (do **XSS** hoặc thư viện độc) đọc được `localStorage`, nên lấy được token và dùng được tới khi hết hạn 12 giờ. Cách an toàn hơn: **cookie `HttpOnly`** (JavaScript không đọc được), `Secure` (chỉ qua HTTPS), `SameSite=Lax` hoặc `Strict`, kèm **token CSRF**; **bảng phiên phía máy chủ** để hủy từng phiên khi đăng xuất; và **CSP** (Content-Security-Policy) hạn chế mã được chạy. Đây đúng là phần đề yêu cầu mà nhóm đã **chọn khác có chủ ý** và chưa làm (xem câu 26).

### Câu 67. IDOR là gì và mã chống thế nào? [Đã làm]
**Đáp.** IDOR (tham chiếu đối tượng trực tiếp không an toàn): tài khoản A đổi mã trẻ trên đường dẫn thành mã của B và đọc được dữ liệu của B vì máy chủ chỉ **ẩn nút ở giao diện** chứ không kiểm tra quyền. Chống ở **tầng truy vấn phía máy chủ**: mọi endpoint của phụ huynh đi qua `owned_child` và `owned_device` (`deps.py`), kiểm tra `child.account_id == tài khoản đang gọi`, không thuộc thì trả **404** (không lộ rằng đối tượng đó tồn tại). Token phụ huynh và token thiết bị còn tách bạch: `current_account` từ chối token `ogk_...`, `current_device` đòi `ogk_...`. Test: `test_another_account_cannot_see_or_touch_my_children_and_devices`, `test_snapshot_needs_the_right_kind_of_token`.

### Câu 68. OTP và SMS: luồng quên mật khẩu hoạt động thế nào? Vì sao lưu băm? [Đã làm]
**Đáp.** Ba bước: (1) `POST /auth/password/forgot`: máy chủ luôn trả **cùng một thông điệp**, nếu có tài khoản thì sinh mã 6 số bằng bộ sinh số ngẫu nhiên an toàn mật mã (`secrets`), lưu **bản băm** cùng hạn 5 phút; (2) `verify`: so mã (sai thì tăng bộ đếm **và lưu bộ đếm dù trả lỗi**, đủ 5 lần sai thì khóa mã); đúng thì phát **reset token** (JWT mục đích "reset", sống 10 phút); (3) `reset`: đặt mật khẩu mới và **tăng `token_epoch`** (đăng xuất mọi phiên cũ, và reset token dùng một lần). Lưu băm để lộ cơ sở dữ liệu cũng không lộ mã. **SMS chưa nối thật**: chế độ phát triển (`OGK_DEV_MODE`) trả mã trong phản hồi (`devCode`); tắt chế độ này thì không bao giờ trả mã (test `test_production_mode_never_returns_the_otp`). Khi nối SMS thật phải lo "SMS pumping" (kẻ xấu bấm quên mật khẩu hàng loạt để làm cạn tiền): giới hạn theo số điện thoại và IP, có thể thêm CAPTCHA.

### Câu 69. STRIDE là gì? Kể ba mối đe dọa của hệ thống. [Một phần]
**Đáp.** STRIDE là sáu loại đe dọa: **S**poofing (giả mạo), **T**ampering (sửa đổi), **R**epudiation (chối bỏ), **I**nformation disclosure (lộ thông tin), **D**enial of service (từ chối dịch vụ), **E**levation of privilege (nâng quyền). Ba ví dụ trong `THREATMODEL.md`: **T05** chính trẻ sửa sổ tay agent (Tampering, mức Cao, chưa có ACL); **T06** chính trẻ chỉnh đồng hồ để có thêm quota (Tampering, mức Cao, mới chống được một nửa nhờ đồng hồ đơn điệu); **T10** sản phẩm bị lạm dụng làm phần mềm theo dõi lén (Spoofing và Information disclosure, mức Cao; đã chặn bằng đồng ý hai bên, biểu tượng luôn hiện, dữ liệu tối thiểu; còn hở: agent chưa tự dừng khi Tray không chạy). Tổng cộng 19 mối đe dọa kèm checklist ASVS.

### Câu 70. HMAC ký chính sách để làm gì? Làm thế nào? [Thiết kế]
**Đáp.** Hiện bản chính sách nằm trong sổ tay SQLite nên trẻ (hoặc phần mềm lạ) **sửa được**. HMAC cho agent **phát hiện** sửa đổi: máy chủ tính `HMAC-SHA256(khóa, bản chính sách + số phiên bản)` và gửi kèm; agent kiểm tra **khi tải và khi đọc lại từ sổ tay**, không khớp thì **từ chối** và tải lại. Khóa phải ở nơi trẻ **không đọc được** (ProgramData với ACL, bảo vệ bằng DPAPI) hoặc dùng **chữ ký bất đối xứng** (máy chủ ký, agent chỉ giữ khóa công khai) để khóa ký không nằm trên máy trẻ. Số phiên bản nằm **trong** phần được ký để chống kẻ phát lại một bản cũ hơn. Hiện **chưa làm**.

### Câu 71. AES-GCM là gì, vì sao dùng cho dữ liệu lưu trữ? [Lý thuyết]
**Đáp.** AES-GCM là mã hóa **có xác thực** (AEAD): vừa **giữ bí mật** vừa **phát hiện sửa đổi** (thẻ xác thực), nên chỉ giải mã được dữ liệu nguyên vẹn. Mỗi lần mã hóa phải dùng một **nonce** (số dùng một lần, thường 96 bit) **không bao giờ lặp** với cùng khóa, nếu không an toàn sụp đổ. Dùng cho các trường nhạy cảm (đề F5) để người đọc được file cơ sở dữ liệu cũng không thấy rõ. Khóa lấy từ biến môi trường hoặc DPAPI, **không để trong mã**. Hiện **chưa làm**; mật khẩu, mã xác minh, token chỉ lưu băm.

### Câu 72. "Chính trẻ là người tấn công": những cách trẻ có thể lách và đối phó? [Một phần]
**Đáp.** Xếp theo mức dễ: (1) đổi DNS, bật DoH hoặc VPN (câu 43 đến 45); (2) chỉnh đồng hồ (câu 60); (3) sửa sổ tay hoặc đọc token ở `%LOCALAPPDATA%` (câu 55); (4) kết thúc tiến trình hoặc gỡ (câu 50, 56); (5) dùng tài khoản quản trị (câu 61). Giờ Xanh **dựa trên đồng thuận**, không phải khóa cứng, và **cố ý không chống gỡ hay che giấu** (Quy định 4 và đề cùng cấm chế độ ẩn). Trẻ quyết tâm lách vẫn lách được; app bảo đảm việc đó **để lại dấu vết và phụ huynh biết** (máy ngoại tuyến, "Đã gỡ app", sự kiện cảnh báo). Phần mềm kiểm soát không thay được đối thoại trong gia đình.

### Câu 73. Làm sao tránh bị lạm dụng thành phần mềm theo dõi lén (stalkerware)? [Một phần]
**Đáp.** Thiết kế làm trái từng nhu cầu của kẻ theo dõi lén: **không cài mà người kia không biết** (người dùng máy phải tự gõ "đồng ý" trên chính máy, `enroll.is_agreement`); **không giấu biểu tượng** (Tray không có nút ẩn hay thoát); **không thu nhiều** (không phím, tin nhắn, ảnh màn hình; máy chủ từ chối trường lạ); **không khó gỡ** (tự gỡ được cả khi mất mạng); **người bị quản lý thấy** đúng dữ liệu và những lần người quản lý đã xem. Phạm vi sử dụng hợp pháp được nêu ở `PRIVACY.md`. **Còn hở:** `ogk_agent run` chạy một mình (không có Tray) vẫn đếm; cần ràng buộc "không có biểu tượng thì agent tự dừng" (đề F5) và thông báo định kỳ. Đây là việc ưu tiên cao.

---

## G. Dữ liệu, đồng thuận, pháp lý

### Câu 74. Luồng đồng thuận hai bên diễn ra thế nào? Vì sao trẻ phải tự gõ "đồng ý"? [Đã làm]
**Đáp.** Phụ huynh đọc chính sách, tích đồng ý rồi mới tạo mã (`parent_agrees`, thiếu thì 422). Trẻ nhập mã trên máy mình, máy chủ trả **đúng nội dung thu và không thu** (`content.py`) cùng `claim_token` dùng một lần. Trẻ **tự quyết**: ở agent phải **gõ chữ "đồng ý"** (`enroll.is_agreement`: gõ gì khác hoặc để trống đều là không đồng ý); ở web phải tích "Mình đã đọc và hiểu" rồi bấm "Mình đồng ý". Chỉ khi trẻ đồng ý máy chủ mới **cấp token (một lần)** và ghi thời điểm đồng ý của hai bên cùng phiên bản chính sách. Trẻ **không đồng ý cũng được báo lên** và ghi nhật ký, để phụ huynh thấy. Phụ huynh không thể tự ghép máy mà không có trẻ.

### Câu 75. Thu hồi đồng thuận "không bị từ chối" được cài thế nào? [Đã làm]
**Đáp.** Yêu cầu thu hồi chỉ có **một đường xử lý**: `confirm-revoke`. Gọi `approve` hay `reject` trên yêu cầu thu hồi trả **409** (test `test_revoke_request_can_only_be_confirmed_never_rejected_or_approved_like_others`). Xác nhận xong, `stop_managing` đổi trạng thái máy, hủy lệnh và yêu cầu đang chờ, rung chuông `revoked`; từ đó **mọi cuộc gọi của máy bị từ chối 403** (kể cả gửi sự kiện và giữ WebSocket) nên máy **ngừng ghi ngay**. Agent gặp 403 thì xóa số liệu đã thu thập, gỡ mọi chặn, vòng chạy tự kết thúc. Trẻ còn có đường **tự gỡ** không cần ai.

### Câu 76. App thu gì, không thu gì, và chứng minh bằng mã ra sao? [Đã làm]
**Đáp.** **Thu:** thời gian dùng máy; tên chương trình ở cửa sổ trước nhất (viết thường); (khi có DNS proxy) tên miền, không đường dẫn; yêu cầu xin thêm giờ. **Không thu:** tiêu đề cửa sổ, nội dung trang, tin nhắn, phím gõ, ảnh màn hình, camera, micro, mật khẩu, vị trí con trỏ. Chứng minh: cảm biến chỉ gọi các hàm lấy **tên tiến trình** và thời gian rảnh tay (`sensors/windows.py`, không có đọc tiêu đề cửa sổ); `UsageEventIn` dùng `extra="forbid"` nên máy chủ **từ chối trường lạ**; bảng `usage_events` chỉ có tên và số phút. Bảng đầy đủ ở `PRIVACY.md`.

### Câu 77. Lưu 90 ngày và "Xóa toàn bộ dữ liệu" hoạt động thế nào? [Đã làm]
**Đáp.** **Tự xóa:** `retention.purge_loop` chạy lúc khởi động rồi mỗi giờ, xóa `usage_events` có `local_date` cũ hơn 90 ngày và ghi nhật ký "Xóa dữ liệu cũ" để trẻ thấy. **Xóa toàn bộ** (`DELETE /children/{id}/data`): máy chủ xóa ngay `usage_events` và `requests`, đặt lại giờ thưởng, tạo lệnh `delete-data` cho máy trẻ (máy ngoại tuyến thì lệnh nằm chờ; phụ huynh thấy Đã gửi, Máy trẻ đã nhận, Đã áp dụng); **giữ** quota, lịch, danh sách ứng dụng và tên miền, và **nhật ký truy cập**. **Điều cần nói thật:** chỉ `usage_events` tự xóa sau 90 ngày; `requests`, `commands`, `audit` chưa có hạn tự xóa (đã ghi ở `PRIVACY.md`, mục 6).

### Câu 78. Nghị định 13/2023 nói gì về dữ liệu của trẻ em? Thiết kế của nhóm khớp thế nào? [Lý thuyết]
**Đáp.** Theo Điều 20 của Nghị định 13/2023/NĐ-CP (hiệu lực từ 01/7/2023; **cần đối chiếu văn bản gốc khi trích dẫn**): xử lý dữ liệu cá nhân của trẻ em phải vì lợi ích tốt nhất của trẻ; cần sự đồng ý của **cha mẹ hoặc người giám hộ** và của **chính trẻ khi từ đủ 7 tuổi**; cha mẹ có quyền **rút lại** sự đồng ý; bên xử lý phải **xác minh tuổi** của trẻ; và có trường hợp phải ngừng xử lý, xóa dữ liệu. Từ 01/01/2026 còn có Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15. **Khớp:** hai bên cùng đồng ý (ngay cả trẻ 6 tuổi chưa cần theo luật nhưng nhóm vẫn xin đồng ý của trẻ, mạnh hơn yêu cầu), quyền thu hồi và xóa, dữ liệu tối thiểu. **Chưa khớp:** **không xác minh tuổi** (chỉ nhận năm sinh do phụ huynh nhập). Nhóm chưa đối chiếu từng điều khoản nên không khẳng định "tuân thủ đầy đủ".

### Câu 79. Vì sao nhật ký kiểm toán ghi cả việc phụ huynh XEM dữ liệu? Trẻ xem được gì? [Đã làm]
**Đáp.** Đề (NT5) cho trẻ quyền xem nhật ký; Quy định 4 cấm phụ huynh xem nhiều hơn những gì trẻ được thông báo. Nên `/reports` và `/audit` **ghi một dòng nhật ký trước khi trả dữ liệu**, không có cách xem báo cáo mà không để lại dấu vết (lặp lại trong 60 giây chỉ ghi một lần để tải lại trang không làm đầy nhật ký). Trẻ xem được **những dòng của phụ huynh** ("Bố mẹ xem Báo cáo", "Bố mẹ duyệt một yêu cầu", ...) trong Màn hình minh bạch. Test: `test_parent_viewing_the_report_is_logged_and_the_child_can_see_it`. Địa chỉ IP của phụ huynh đã được lưu từ 17/11/2026 (chỉ phụ huynh thấy; trẻ không nhận trường này; không ghi IP máy trẻ). Từ 17/11/2026 mọi thay đổi chính sách ghi cả **giá trị cũ → mới** (ví dụ `Trò chơi A: quy tắc Giới hạn 1 giờ → Chặn`, `Thêm: mxh.example`), và trẻ thấy cùng chi tiết đó; test `test_policy_audit.py`. **Còn lệch nhỏ:** khi sửa thông tin trẻ, nhật ký ghi tên cũ → mới nhưng năm sinh chỉ ghi giá trị mới.

---

## H. Kiểm thử và đo lường

### Câu 80. Có bao nhiêu test, loại nào? Các kịch bản tích hợp là gì? [Đã làm]
**Đáp.** **449 test đều đạt**: web 166, server 94, agent 189. Đề cần ≥ 15 unit test và 5 kịch bản tích hợp. Phần lớn test web và agent là đơn vị; test server là **tích hợp mức API** (`TestClient`, SQLite trong bộ nhớ, đồng hồ giả để tua giờ); **12 kịch bản e2e** trong `agent/tests/test_e2e.py` chạy **agent thật với server thật qua mạng**: ghép nối, phút lên dashboard không đếm trùng, thêm ứng dụng mới, chính sách qua chuông, cộng giờ, xóa dữ liệu thắng phút đang chờ, thu hồi, tự gỡ, vòng chạy tự kết thúc, xin giờ qua cổng Tray, màn minh bạch, yêu cầu thu hồi. Nhật ký chạy thật: `docs/ket-qua-test/`.

### Câu 81. Làm sao chứng minh "không đếm trùng" dù gửi lại? [Đã làm]
**Đáp.** Ba tầng: (1) agent đặt `client_event_id` riêng cho mỗi sự kiện và chỉ xóa khỏi hàng đợi **sau khi gửi xong** (`test_failed_upload_keeps_the_events_and_resends_the_same_ids`); (2) máy chủ có ràng buộc duy nhất và đếm vào "trùng" (`test_ingest_dedupes_resent_batches_and_ignores_bad_timestamps`: gửi cùng một lô nhiều lần, kết quả như một lần); (3) e2e `test_minutes_reach_the_parents_dashboard_and_are_never_counted_twice` kiểm tra trên dashboard. Máy chủ còn bỏ sự kiện có giờ ở tương lai quá 5 phút hoặc quá hạn lưu.

### Câu 82. Đo CPU và RAM của agent thế nào, ra sao với 30 mẫu? [Đã làm]
**Đáp.** **Phương pháp (M4.1):** chạy agent thật bằng `python -m ogk_agent run` cạnh một OGK-Server thật, đợi 12 giây rồi lấy **một mẫu mỗi giây trong 60 giây** (60 mẫu mỗi chế độ, nhiều hơn 30 mà đề đòi). CPU tính từ thời gian CPU của tiến trình (`GetProcessTimes`) chia cho thời gian thực, tính bằng **% của một lõi** (máy đo có 24 lõi logic); RAM lấy từ `GetProcessMemoryInfo` (working set và bộ nhớ riêng). **Kết quả:** lúc rảnh (mặc định: lấy mẫu 10 giây, heartbeat 60 giây) CPU trung bình **0,05%** của một lõi, working set **39,0 MB** (bộ nhớ riêng 27,0 MB). **Cao điểm giả lập** (lấy mẫu mỗi 0,05 giây, heartbeat mỗi giây, phụ huynh đổi chính sách mỗi giây, tức gấp 200 và 60 lần mặc định): CPU trung bình **5,2%**, p95 theo giây 7,9%, lớn nhất 10,9%; RAM vẫn 38,8 MB, không tăng trong 60 giây đo. **Giới hạn phải nói:** một máy, một lần chạy mỗi chế độ, "cao điểm" là tải nhân tạo chứ không phải trẻ chơi game nặng. Số liệu thô ở `docs/ky-thuat-mang/du-lieu-do/m4_agent_cpu.json`.

### Câu 83. Độ trễ áp dụng chính sách từ dashboard tới máy trẻ đo thế nào? [Đã làm]
**Đáp.** **Phương pháp (M4.3):** đặt mốc `t0` ngay trước khi gọi `PUT /policy/{id}`, `t1` khi sổ tay SQLite của agent đã mang chính sách mới (kiểm tra mỗi 5 ms); độ trễ là `t1 - t0`, đo bằng đồng hồ đơn điệu trên cùng một máy. Đo **30 lần mỗi chế độ**, mỗi lần đổi vào một thời điểm ngẫu nhiên so với nhịp heartbeat, **tách hai chế độ**. **Có chuông WebSocket:** p50 0,375 giây, p95 0,392 giây (n = 30). **Không có chuông** (chỉ heartbeat 60 giây): p50 28,6 giây, p95 56,3 giây, từ 1,0 đến 58,8 giây (n = 30), tức trải trong một chu kỳ heartbeat. Cả hai nhỏ hơn mốc 60 giây của đề; riêng mốc 5 giây của lệnh khẩn chỉ đạt khi có chuông, và lệnh "khóa ngay" chưa có nên chưa đo được. **Giới hạn:** đo trên loopback nên chưa gồm độ trễ mạng thật và thời gian trình duyệt của phụ huynh. Số liệu thô ở `docs/ky-thuat-mang/du-lieu-do/`.

### Câu 84. Ba kịch bản chịu lỗi (M5): mất mạng, máy chủ ngừng, agent bị kết thúc? [Đã làm, có giới hạn]
**Đáp.** Cả ba đã chạy thật với agent thật cạnh máy chủ thật (báo cáo mạng, M5). Phía agent, **mất mạng và máy chủ ngừng** có chung hành vi: vẫn đếm giờ, vẫn áp bản chính sách cũ, thử lại lùi dần (10, 20, 40 rồi 60 giây), có lại thì gửi bù **không trùng**. Phía phụ huynh, máy hiện **ngoại tuyến** sau 180 giây im lặng và lệnh nằm chờ trong cơ sở dữ liệu. **A. Mất mạng 90 giây** (bộ chuyển tiếp TCP nuốt gói): agent đếm đủ 90,0 giây; 2 lần đồng bộ lỗi (`ReadTimeout` sau 15 giây); khi thông lại, đồng bộ và gửi bù sau **10,3 giây**, chuông nối lại sau 44 giây; máy chủ nhận đúng 2 phút từ 150 giây đã đếm. **B. Máy chủ ngừng 90 giây:** kết nối bị từ chối ngay; sau khi máy chủ lên lại, chuông nối sau **9,4 giây**, đồng bộ và gửi bù sau **24,4 giây**; 2/2 phút. **C. Agent bị kết thúc** (`taskkill /F`): **không tự sống lại**; dashboard hiện ngoại tuyến sau **167 giây** (ngưỡng 180 giây tính từ heartbeat cuối cùng); chạy lại thì trực tuyến sau **1,0 giây**, sổ tay còn nguyên số giây đã đếm. Phục hồi tối đa lý thuyết ở A và B là một chu kỳ lùi (≤ 60 giây) cộng thời gian chờ một yêu cầu (15 giây). **Giới hạn:** mất mạng được mô phỏng, không rút cáp thật; "agent bị kết thúc" chưa tự khởi động lại (cần Service Recovery, lát 4).

### Câu 85. Sai số đếm giờ ≤ ±30 giây mỗi giờ: nhóm đã kiểm chứng chưa? [Một phần]
**Đáp.** **Chưa đo một giờ liên tục bằng đồng hồ bấm tay.** Có một số đo gián tiếp: trong kịch bản mất mạng (báo cáo mạng, M5.1, cảm biến giả luôn báo "đang dùng") agent đếm **90,0 giây** trong một cửa sổ 90 giây thật; số này bị lượng tử hóa theo chu kỳ lấy mẫu 10 giây nên sai số tối đa là một chu kỳ ở đầu và cuối cửa sổ, không cộng dồn theo thời gian. Về lý thuyết sai số nhỏ vì thời gian cộng vào là `elapsed` đo bằng đồng hồ đơn điệu giữa hai lần lấy mẫu (10 giây), và chỉ tính khi chưa rảnh tay quá 300 giây; sai số chính đến từ **độ hạt 10 giây** (đổi ứng dụng hay rời máy giữa hai lần lấy mẫu thì lệch tối đa một chu kỳ mỗi lần chuyển), và từ việc `MAX_GAP_TICKS = 3` cắt khoảng trống lớn. Cách kiểm chứng: bấm giờ một giờ dùng liên tục rồi so tổng phút agent báo; hoặc chạy script thử với cảm biến giả. Chỉ được nói "đạt" sau khi có số đo.

---

## I. Câu hỏi "bẫy" và cách trả lời trung thực

### Câu 86. "Cho thầy xem agent khóa máy được không?" [Một phần]
**Đáp.** "Dạ chưa. Agent hiện đếm giờ và **quyết định** đúng (có 21 test cho luật), rồi ghi nhật ký 'đáng lẽ sẽ khóa máy' và báo cho trẻ ở Tray; **khóa thật là lát 3, nhóm chưa làm**. Em xin demo phần **mô phỏng trên web** (màn 'Đã hết giờ hôm nay', 'Đã tới giờ ngủ') và phần agent thật đang đếm giờ, gửi phút lên dashboard." Không nói "gần xong" nếu chưa có.

### Câu 87. "DNS proxy của nhóm đâu?" [Thiết kế]
**Đáp.** "Dạ chưa có, đây là lát 5. Nhóm đã có **thiết kế đầy đủ** (luồng gói tin, vì sao chọn DNS proxy, các cách vượt và đối phó) ở báo cáo kỹ thuật mạng, và bộ dữ liệu 90 truy vấn cộng bảng phân loại 211 mục để kiểm thử. Em đã chạy bộ dữ liệu qua hàm đối chiếu của web: ban đầu nó chỉ khớp chính xác nên bỏ sót tên miền con (30/50); nhóm đã sửa thành khớp theo ranh giới nhãn (50/50, 0 chặn nhầm trên 40) và có test; DNS proxy sẽ dùng cùng thuật toán."

### Câu 88. "Vì sao nhóm lệch đề: token không phải cookie, không có bản điện thoại, mã ghép nối 6 số?" [Một phần]
**Đáp.** Trả lời theo mẫu **"thừa nhận, lý do, kế hoạch"**: mật khẩu 8 ký tự và khóa 10 lần từng là hai chỗ lệch đề, **đã sửa ngày 17/11/2026** (nay là 10 ký tự và 5 lần), nên nói "đã sửa" chứ không nói "sẽ sửa"; token Bearer là chọn thiết kế có đánh đổi (miễn CSRF, nhưng XSS đánh cắp được), nhóm biết và nêu đề xuất cookie `HttpOnly` kèm hủy phiên phía máy chủ; bản điện thoại: quyết định 23/10/2026 chỉ làm bản máy tính, **lệch đề**, trang rộng tối thiểu 1280 px; mã 6 số bù bằng hạn 10 phút, giới hạn tần suất và tối đa 5 lần thử, tăng lên 8 ký tự rất dễ. Bảng đầy đủ ở `01-doi-chieu-yeu-cau.md`, mục 7.

### Câu 89. "AI viết bao nhiêu? Em có hiểu mã không? Giải thích hàm này đi." [Một phần]
**Đáp.** Nói thật về mức dùng AI (95 trong 97 commit có đồng tác giả Claude, xem `AI_USAGE.md`) và về quy trình kiểm soát: **hỏi-đáp bắt buộc** trước mỗi thay đổi mã, test, đối chiếu mã khi viết tài liệu. Để chứng minh hiểu, mỗi người nên giải thích trôi chảy **ba đoạn mã**: (1) `policy.evaluate`: hàm thuần, thứ tự hết quota, khung khóa, quy tắc ứng dụng, nhắc; làm tròn lên để không báo "0 phút" khi còn vài giây; (2) `agent.record_sample` cộng `sync_once` cộng `UsageMeter.flush`: đếm, đưa phút tròn vào hàng đợi, gửi lô, xóa sau khi gửi xong; (3) `deps.owned_child` và `security.verify_password`: chống IDOR và so sánh thời gian không đổi. Nếu bị hỏi hàm lạ: "em chưa đọc kỹ hàm này, em xin mở ra đọc", đừng đoán.

### Câu 90. "Điểm yếu lớn nhất của hệ thống là gì?" [Một phần]
**Đáp.** Hai điểm, nói theo thứ tự: (1) **chưa chặn thật và chưa có DNS proxy**, nên phần "kiểm soát" mới ở mức quyết định và mô phỏng; (2) **dữ liệu và cấu hình agent nằm ở nơi trẻ sửa được** (`%LOCALAPPDATA%`, chính sách không ký), nên các cách lách đơn giản như sửa sổ tay hay chỉnh đồng hồ chưa được chặn. Điểm tốt phải nói kèm: minh bạch và đồng thuận làm tốt (đạt F3.3, F3.4, F4.1), bộ test dày, và tài liệu nêu rõ từng chỗ chưa làm.

### Câu 91. "Nếu có thêm một tuần, nhóm làm gì trước?" [Thiết kế]
**Đáp.** Theo thứ tự có lợi nhất: (1) nhóm việc nhỏ đã xong ngày 17/11 (mật khẩu 10 ký tự, khóa 5 lần, khớp tên miền con, top 10, từ chối khóa mặc định, `requirements.txt`, IP và giá trị cũ → mới trong nhật ký, seed); (2) **lát 3, chặn thật** (khóa máy, kết thúc tiến trình, SHA-256; chuỗi cảnh báo 10/5/1 và ân hạn 60 giây đã có từ 21/11); (3) **lát 5, DNS proxy** với 6 nhóm, SafeSearch, đối phó DoH; (4) ký HMAC chính sách và chống chỉnh đồng hồ. Mỗi việc **hỏi-đáp trước** (Quy định 3) và thêm test cùng lúc. Bảng đầy đủ: `01-doi-chieu-yeu-cau.md`, mục 8.

### Câu 92. "Vì sao không chặn trẻ gỡ app? Như vậy còn quản lý được gì?" [Một phần]
**Đáp.** Vì Giờ Xanh là công cụ **đồng hành, không phải theo dõi lén**. Phần mềm mà đối tượng bị quản lý **không thể gỡ** thì thực chất là theo dõi cưỡng ép; Quy định 4 và đề (F5 chống lạm dụng) đều đòi không chế độ ẩn, không chống gỡ. Nhóm chọn: trẻ tự gỡ được nhưng **việc đó ghi nhật ký và phụ huynh thấy ngay** (máy "Đã gỡ app" hoặc ngoại tuyến); và có đường **yêu cầu thu hồi** chính thức mà phụ huynh không từ chối được. Giá trị quản lý đến từ **sự đồng thuận** và minh bạch, không từ việc nhốt trẻ.

### Câu 93. "Vì sao web hỏi lại mỗi 2,5 giây thay vì WebSocket?" [Đã làm]
**Đáp.** Hỏi định kỳ **đơn giản và bền**: mỗi lần là một yêu cầu HTTP độc lập, tự phục hồi khi mất mạng, chạy ở mọi môi trường, không phải giữ kết nối hay lo nối lại. Web chấp nhận độ trễ vài giây (làm mới dashboard), khác với **lệnh khẩn xuống máy trẻ** cần tức thì nên dùng WebSocket. Nhược điểm: tốn yêu cầu và máy chủ dựng cả trạng thái mỗi lần (workflow.md mục 7 ghi việc tối ưu bằng ETag hay chuông cho web). Có thể đổi sang WebSocket hay SSE nếu cần tức thì hơn.

### Câu 94. "Điểm cộng nhóm làm được gì?" [Một phần]
**Đáp.** Năm mục điểm cộng của đề (thưởng giờ theo nhiệm vụ, proxy HTTP(S) hoặc WFP, nhắc nghỉ mắt 20-20-20, tạm nghỉ 2 giờ của phụ huynh, TOTP) **nhóm chưa làm cái nào**. Nói thẳng, rồi nêu phần **làm vượt đề**: Màn hình minh bạch ở cả web và Tray cùng một nguồn dữ liệu; ghi nhật ký cả việc xem; thu hồi không từ chối được; cổng nội bộ Tray có kiểm `Origin` và `Host`; 12 kịch bản e2e; "xóa trước, gửi sau". Hai điểm cộng rẻ nhất để làm tiếp: 20-20-20 và tạm nghỉ 2 giờ.

### Câu 95. "Thang điểm và demo D1 là gì, nhóm đã đối chiếu chưa?" [Một phần]
**Đáp.** File đề nhóm nhận **thiếu mục 1 đến 3 và 7** (nguyên tắc NT1 đến NT4, thang điểm, các demo D1 trở đi). Nhóm đã đối chiếu **toàn bộ các mục có trong file** (4, 5, 6, 8 và Phụ lục) và sẽ xin thầy bản đầy đủ để đối chiếu thêm. Trong lúc chờ, nhóm đọc "demo D1" là cảnh báo 10/5/1 phút với ân hạn 60 giây ở F1 Từ 21/11/2026 agent đã có đủ chuỗi 10, 5, 1 phút và 60 giây ân hạn (`policy.evaluate`, `WARNING_MINUTES`, `GRACE_SECONDS`), Tray báo một lần mỗi mốc; bản mô phỏng trên web vẫn chỉ có một mốc.

---

## J. Hỏi khi xem demo (đáp ngắn)

### Câu 96. Bấm "Duyệt" xong bao lâu máy trẻ nhận? [Đã làm]
**Đáp.** Có WebSocket: **0,38 giây** (p50; p95 0,39 giây; chuông rồi heartbeat, rồi ba nấc "đã gửi, đã nhận, đã áp dụng"). Không có WebSocket: trải đều trong chu kỳ heartbeat, p50 29 giây và lớn nhất 59 giây. Đề yêu cầu 5 giây cho lệnh khẩn và 60 giây cho chính sách. Đã đo **30 mẫu mỗi chế độ** (báo cáo mạng, M4.3), trên loopback.

### Câu 97. Tắt mạng máy trẻ thì sao? [Đã làm]
**Đáp.** Agent vẫn đếm giờ và áp chính sách cũ; sự kiện vào hàng đợi. Sau 180 giây máy chủ hiện máy **ngoại tuyến**; lệnh phụ huynh gửi lúc đó **nằm chờ** và tới ở heartbeat đầu tiên khi có mạng lại. Có mạng thì gửi bù, không trùng. Trên web mô phỏng, nút "Cho máy trẻ ngoại tuyến" trong "Công cụ demo" thể hiện điều này. **Đo thật (M5.1):** mất mạng 90 giây, agent đếm đủ 90 giây; khi thông lại, đồng bộ và gửi bù sau 10,3 giây; máy chủ nhận đúng số phút, không mất, không trùng.

### Câu 98. Trẻ gỡ app thì phụ huynh thấy gì? [Đã làm]
**Đáp.** Máy hiện trạng thái **"Đã gỡ app"** kèm thời điểm, và nhật ký có dòng **"Gỡ app"**; máy chủ cắt mọi quyền của máy đó ngay (mọi cuộc gọi sau bị 403), hủy lệnh và yêu cầu đang chờ. Dữ liệu đã thu được **giữ nguyên** cho tới khi bị xóa hoặc quá 90 ngày (gỡ máy không làm mất dữ liệu của trẻ). Test: `test_child_can_uninstall_and_is_cut_off_at_once`, `test_unlinking_a_device_keeps_the_childs_data`.

### Câu 99. "Xóa toàn bộ dữ liệu" có xóa trên máy trẻ không? [Đã làm]
**Đáp.** Có. Máy chủ xóa **ngay**; máy trẻ xóa khi nhận lệnh `delete-data` (số giây đã dùng, hàng đợi, giờ thưởng). Máy ngoại tuyến thì lệnh chờ, phụ huynh thấy Đã gửi, Máy trẻ đã nhận, Đã áp dụng. Việc xóa hiện trong **nhật ký và Màn hình minh bạch** của trẻ. Giữ lại quota, lịch, danh sách ứng dụng, tên miền và nhật ký.

### Câu 100. Đăng nhập sai nhiều lần thì sao? [Đã làm]
**Đáp.** Cùng một chuỗi định danh (tên đăng nhập hoặc số điện thoại, đúng như người dùng gõ) sai **5 lần trong 15 phút** thì bị khóa tạm (429, "thử lại sau 15 phút"); đăng nhập đúng thì xóa số lần sai; ngoài ra mọi IP bị giới hạn 300 yêu cầu mỗi phút. Thông điệp lỗi luôn chung. **Nói thẳng:** (a) khớp đề (5 lần) từ 17/11/2026, trước đó nhóm đặt 10; (b) cùng một tài khoản mà gõ tên đăng nhập hay số điện thoại là hai khóa riêng nên kẻ xấu có thêm lượt thử; (c) cửa sổ trượt nên khóa tối đa 15 phút tính từ lần sai đầu; (d) chưa có test chứng minh hết khóa sau 15 phút.

### Câu 101. Quên mật khẩu hoạt động thế nào khi chưa có SMS? [Đã làm]
**Đáp.** Luồng ba bước đủ (xin mã, nhập mã, đặt mật khẩu) và đã test; **chỉ bước gửi SMS đang giả lập**. Ở chế độ phát triển (`OGK_DEV_MODE`) mã hiện ở màn nhập mã ("Chế độ phát triển: mã của bạn là ..."). Chạy thật phải tắt chế độ này và nối cổng SMS qua API của nhà cung cấp (một yêu cầu HTTPS gồm số điện thoại, nội dung và khóa API).

### Câu 102. Đăng nhập Google là thật à? [Một phần]
**Đáp.** **Giả lập.** Cửa sổ "chọn tài khoản" do web vẽ và máy chủ **tin email** web gửi lên. Bản thật phải dùng OAuth 2.0 / OpenID Connect: người dùng đăng nhập ở trang của Google (ứng dụng **không bao giờ thấy mật khẩu Gmail**), Google trả `id_token` có chữ ký, và máy chủ phải **kiểm tra chữ ký, người nhận (audience) và hạn** của `id_token` rồi mới tin email. Chưa làm bước kiểm tra này nên tính năng chỉ để thử.

### Câu 103. Trẻ xin thêm giờ khi đang có yêu cầu chờ thì sao? [Đã làm]
**Đáp.** Không gửi thêm được: mỗi thiết bị chỉ có **một yêu cầu xin giờ đang chờ**, gửi thêm trả 409 (test `test_only_one_pending_time_request_per_device_and_the_child_can_cancel_it`); trẻ có thể **hủy** yêu cầu đang chờ rồi gửi lại. Màn của trẻ nói rõ: "Khi còn yêu cầu đang chờ, bạn chưa gửi thêm được." Phụ huynh có thể duyệt với số phút **khác** số trẻ xin ("Đổi số phút").

### Câu 104. Hai tab (phụ huynh và máy trẻ) cập nhật cho nhau thế nào trong bản mô phỏng? [Đã làm]
**Đáp.** Bản mô phỏng lưu toàn bộ dữ liệu trong `localStorage`; khi một tab ghi, trình duyệt phát sự kiện `storage` cho các tab cùng nguồn gốc, tab kia nghe và cập nhật. Vì vậy ghép nối "tự báo" ở tab phụ huynh khi trẻ đồng ý ở tab máy trẻ. Với máy chủ thật thì hai bên chỉ thấy nhau **qua máy chủ** (polling 2,5 giây, WebSocket cho agent).

### Câu 105. Vì sao nút "Công cụ demo" có nhãn "chỉ có ở bản bấm thử"? [Đã làm]
**Đáp.** Để không ai nhầm đó là **tính năng của sản phẩm**: nó tạo tình huống trình bày (cộng phút, dùng hết quota, nhảy giờ tới 20:50 hoặc 21:05, mở ứng dụng hay trang bị chặn, cho máy ngoại tuyến) mà không phải chờ. Ở chế độ máy chủ thật, nút nhảy giờ bị ẩn vì thời gian là thời gian thật. Khi demo nên nói câu này trước để thầy không hiểu là agent đang chặn thật.
