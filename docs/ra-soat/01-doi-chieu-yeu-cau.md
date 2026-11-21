# Đối chiếu yêu cầu của thầy (DoAn01) với sản phẩm Giờ Xanh

> Rà soát ngày 2026-11-16 trên nhánh `feature/agent-tray-ui` (commit `ef746b8`).
> **Cập nhật 2026-11-17** (nhánh `feature/sua-loi-nho-xac-thuc`, chưa commit): đã sửa tám việc nhỏ của nhóm 1 sau hỏi-đáp Quy định 3 (mật khẩu tối thiểu 10 ký tự, khóa đăng nhập sau 5 lần sai, khớp tên miền con, top 10, từ chối khóa bí mật mặc định, `agent/requirements.txt`, ghi IP và giá trị cũ → mới vào nhật ký, dữ liệu mẫu cho server). Hàng F5.1, F2.3, F3.2, F4.4 và F5.5, bảng tổng hợp và số test đã theo mã mới.
> **Cách làm:** đọc đề `DoAn01.docx`; đọc mã `agent/`, `server/`, `web/`; chạy cả ba bộ test (lúc rà soát: web 159, server 76, agent 189, tổng 424; sau khi sửa lỗi nhỏ ngày 17/11: web 166, server 94, agent 189, tổng 449; đều đạt);
> chạy web ở chế độ mô phỏng và thử từng màn của phụ huynh lẫn của trẻ; kiểm tra bố cục điện thoại.
> Chỉ vào file và **tên hàm hoặc tên test** (không ghi số dòng) để tài liệu không lỗi thời mỗi lần sửa mã.
> Các việc "Có nháp" nghĩa là mình đã soạn bản nháp kèm theo; nhóm phải đọc, sửa và xác nhận trước khi nộp.

## 0. Đọc trước khi xem bảng

**File đề bị thiếu phần.** `DoAn01.docx` bắt đầu từ mục 4 và nhảy từ mục 6 sang mục 8. Các mục 1, 2, 3 và 7 không có trong file, nên:

- không biết **thang điểm** và trọng số từng phần (đề có nói "tính vào điểm khá/giỏi", "điểm thưởng" nhưng không có con số);
- không biết **demo D1** (đề ghi "Quan sát được trong demo D1" ở F1) và các demo khác là gì;
- không biết **nguyên tắc NT1 đến NT4** (đề chỉ nhắc NT5: trẻ được quyền xem nhật ký kiểm toán).

Nên xin thầy bản đầy đủ. Bảng dưới đây chỉ bám các mục 4, 5, 6, 8 và Phụ lục có trong file.

**Mức của đề:** BẮT BUỘC = điều kiện cần để được chấm; NÊN CÓ = tính vào điểm khá/giỏi; CÓ THÌ TỐT = điểm thưởng. Riêng F5 là "yêu cầu tối thiểu" nên xếp ngang BẮT BUỘC.

**Tình trạng:**

| Nhãn | Nghĩa |
|---|---|
| **Đạt** | Tiêu chí nghiệm thu trong đề chứng minh được bằng mã và test, hoặc đã thử thật |
| **Một phần** | Đạt một phần tiêu chí, hoặc đạt ở bản mô phỏng trên web nhưng agent thật chưa làm |
| **Chưa** | Chưa có, hoặc chưa chứng minh được |

## 1. Kết luận ngắn

| Nhóm | Số mục | Đạt | Một phần | Chưa |
|---|---|---|---|---|
| Mục 4.3 giao thức (bắt buộc đặc tả) | 5 | 4 | 1 | 0 |
| BẮT BUỘC và tối thiểu F1 đến F5 | 28 | 15 | 9 | 4 |
| Mục 6, báo cáo kỹ thuật mạng M1 đến M6 | 6 | 2 (M2, M5) | 4 | 0 |
| NÊN CÓ | 5 | 0 | 2 | 3 |
| CÓ THÌ TỐT (cộng cả TOTP của F5) | 5 | 0 | 0 | 5 |

Năm điều cần biết:

1. **Agent mới xong lát 1 và 2 trong 5 lát.** Nó đếm giờ, ghi nhật ký và có biểu tượng khay cho trẻ, nhưng **chưa chặn thật** (`LogOnlyActions`), chưa là Windows Service, chưa có DNS proxy. Gần như toàn bộ F2 và phần "khóa thật" của F1 phụ thuộc vào đây. Đây là khoảng trống lớn nhất, và cũng là phần "trọng tâm đánh giá: kỹ thuật hệ thống và mạng" của đề.
2. **Điểm mạnh nhất là minh bạch và đồng thuận** (F3.3, F3.4, F4.1, F4.4 đạt; ghi nhật ký cả việc phụ huynh xem; trẻ thấy cùng một nguồn dữ liệu; thu hồi đồng thuận không thể từ chối). Nên nói rõ khi vấn đáp.
3. **Một nhóm lệch nhỏ sửa nhanh** (mỗi việc dưới nửa ngày). **Đã sửa ngày 17/11/2026:** mật khẩu 10 ký tự, khóa 5 lần sai, khớp tên miền con, top 10, từ chối khóa bí mật mặc định, `requirements.txt`, ghi IP vào nhật ký, dữ liệu mẫu cho server. Nhóm này đã xong, gồm cả giá trị cũ → mới cho mọi thay đổi chính sách (F4.4). Xem mục 8.
4. **Dashboard không dùng được trên điện thoại.** Đã đo: trang có bề rộng tối thiểu 1280 px nên ở màn 390 px bị tràn ngang. Khớp với quyết định ngày 23/10/2026 "chỉ làm bản máy tính", nhưng **lệch đề** (mục 4.2 và mục 8 đều ghi dùng được trên trình duyệt điện thoại).
5. **Số đo thật đã có (17/11/2026) nhưng chưa đủ.** Báo cáo kỹ thuật mạng đã đo: CPU và RAM của agent (rảnh 0,05% một lõi, 39 MB), độ trễ áp dụng chính sách (0,375 giây khi có chuông, 30 lần), độ trễ DNS trên **nguyên mẫu** (agent chưa có DNS proxy), ba kịch bản chịu lỗi và các thử nghiệm đường vòng. **Vẫn chưa đo:** sai số đếm giờ ±30 giây mỗi giờ bằng bấm giờ một giờ liên tục; độ trễ DNS với DNS proxy thật của agent; khóa máy trong 5 giây (chưa có lệnh khóa). Không được ghi các mục này như thể đã đo.

## 2. Điểm cộng nằm ở đâu

Đề chia ba mức. "Điểm cộng" là mức **CÓ THÌ TỐT** ("điểm thưởng, không bắt buộc") và dòng "TOTP hai yếu tố là điểm cộng" của F5. Có đúng năm mục:

| Ở đâu trong đề | Nội dung điểm cộng | Tình trạng | Ước lượng công sức |
|---|---|---|---|
| F1 | Cơ chế thưởng giờ khi hoàn thành nhiệm vụ phụ huynh giao | Chưa. Chỉ có phụ huynh cho thêm giờ thủ công (`POST /policy/{id}/bonus`), không có "nhiệm vụ" | Vừa: bảng nhiệm vụ, nút "xong", duyệt, cộng giờ |
| F2 | Proxy HTTP/HTTPS cục bộ lọc theo đường dẫn, hoặc bộ lọc WFP | Chưa | Lớn; chỉ làm sau khi có DNS proxy |
| F3 | Gợi ý "thời gian nghỉ mắt" theo quy tắc 20-20-20 cho học sinh tiểu học | Chưa | Nhỏ: nhắc ở Tray và web sau mỗi 20 phút dùng liên tục |
| F4 | Chế độ "tạm nghỉ của phụ huynh" (tạm dừng kiểm soát 2 giờ, có ghi log) | Chưa | Vừa: một lệnh mới, một dòng nhật ký, một nút |
| F5 | TOTP hai yếu tố | Chưa | Vừa: có thể viết bằng thư viện chuẩn (`hmac`, `hashlib`), thêm màn bật và nhập mã |

Rẻ nhất để có điểm là **20-20-20** và **tạm nghỉ 2 giờ**. Hai việc này nên hỏi-đáp Quy định 3 rồi làm nếu còn thời gian.

Ngoài ra có phần nhóm **làm vượt đề** (mục 6) mà thầy có thể đánh giá cao nếu nói đúng chỗ khi vấn đáp.

## 3. Mục 4.3: vòng đời và giao thức (bắt buộc đặc tả trong báo cáo)

| Mã | Yêu cầu | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|
| P1 | Ghép đôi: mã 8 ký tự hạn 10 phút; agent gửi mã kèm device fingerprint; server trả `device_id` và cặp token (access ngắn hạn, refresh dài hạn); ghi nhận đồng ý của cha mẹ | Một phần | `routers/enroll.py` (`start`, `claim`, `consent`); `models.Pairing`; hạn 10 phút (`OGK_PAIRING_MINUTES`); ghi `parent_consent_at` và `child_consent_at`; trẻ phải tự đồng ý mới có token; test `test_full_pairing_needs_both_sides_and_the_device_token_is_only_given_after_the_child_agrees`, `test_guessing_codes_is_throttled`, `test_wrong_and_expired_codes_get_clear_errors` | Mã 6 chữ số (đề: 8 ký tự; bù bằng giới hạn 10 lần mỗi phút mỗi IP và tối đa 5 lần thử). Chưa gửi device fingerprint. Chỉ có **một** token thiết bị dài hạn, chưa có cặp access/refresh |
| P2 | Heartbeat 60 giây: agent gửi trạng thái, quota đã dùng, `policy_version`; server trả `policy_version` mới nhất và danh sách lệnh chờ; lệch thì `GET /policy` | Đạt | `routers/events.py` (`heartbeat`), `agent.py` (`sync_once`), `config.heartbeat_seconds = 60`; test `test_heartbeat_returns_pending_commands_and_tells_the_agent_when_its_policy_is_stale`, `test_unchanged_policy_is_not_downloaded_again` | Khác nhỏ: số phút đã dùng đi qua `POST /events` (theo lô), không nằm trong heartbeat |
| P3 | Lệnh khẩn qua WebSocket: khóa ngay, mở khóa, cộng thêm 15 phút; độ trễ dưới 5 giây | Đạt | `ws.py` (`notify`), `routers/agent_ws.py`, `agent/chime.py`; test `test_urgent_command_is_pushed_without_waiting_for_the_heartbeat`, e2e `test_parent_edits_reach_the_agent_through_the_bell`, `test_extra_time_from_the_parent_is_applied_on_both_sides`. **Khóa ngay và mở khóa (21/11/2026):** `POST /devices/{id}/lock` và `/unlock` tạo lệnh `lock-now`/`unlock`, rung chuông, ghi nhật ký cho trẻ thấy; agent lưu cờ khóa trong sổ tay và `policy.evaluate` khóa trước mọi lý do khác, không có ân hạn; web có nút "Khóa ngay / Mở khóa" và màn khóa "Bố mẹ đã khóa máy". e2e `test_lock_now_from_the_parent_locks_the_running_agent_within_5_seconds` (heartbeat 30 giây, chỉ có chuông): khóa sau 0,375 / 0,422 / 0,391 giây. Cộng giờ và đổi chính sách tới máy sau 0,375 giây (p50) khi WebSocket đang nối: đo 30 lần, p95 0,392 giây (báo cáo mạng, M4.3) | Số đo trên loopback, chưa gồm độ trễ mạng thật. Khóa màn hình thật có từ 21/11/2026 khi chạy `run --enforce` (xem F1.1) |
| P4 | Ngoại tuyến: áp chính sách trong bộ đệm, tiếp tục đếm, đệm sự kiện, đồng bộ theo lô có khóa chống trùng | Đạt | `agent/store.py` (chính sách, `usage`, `outbox`), `usage.py` (`flush`), `agent.py` (`_upload`), `UsageEvent` có `uq_usage_dedupe`; test `test_offline_agent_keeps_counting_and_catches_up_later`, `test_failed_upload_keeps_the_events_and_resends_the_same_ids`, `test_ingest_dedupes_resent_batches_and_ignores_bad_timestamps`, e2e `test_minutes_reach_the_parents_dashboard_and_are_never_counted_twice` | Chưa thử mất mạng nhiều giờ bằng tay (nên làm ở M5) |
| P5 | Chính sách hết hạn: tự quyết fail-open hay fail-closed sau N ngày mất kết nối và bảo vệ lựa chọn khi vấn đáp | Đạt | **Đã quyết và làm 21/11/2026: fail-open có báo sau N = 7 ngày** (`AgentConfig.policy_grace_days`). Agent lưu lần cuối đồng bộ được (`store.last_contact`, theo giờ thật của F1.5). Trong 7 ngày: áp dụng đủ bản cuối. Quá 7 ngày: điều đáng lẽ khóa thành nhắc, luôn kèm câu "Đã hơn 7 ngày không liên lạc được với máy chủ nên Giờ Xanh chỉ nhắc, không khóa máy", vẫn đếm giờ để gửi bù; lệnh "Khóa ngay" và chính sách bị sửa tay vẫn khóa; có mạng lại là áp dụng đủ ngay. Lý do: máy chủ của gia đình hỏng không được làm trẻ mất máy để học, còn rút mạng để lách thì phải chờ 7 ngày và phụ huynh thấy máy "Ngoại tuyến". Test `test_the_last_policy_is_still_enforced_for_7_days_without_the_server`, `test_after_7_days_without_the_server_blocks_become_reminders_and_the_child_is_told`, `test_the_parents_lock_and_a_tampered_policy_still_lock_after_7_days`, `test_moving_the_clock_8_days_ahead_does_not_expire_the_policy` | Chỉnh đồng hồ tới 8 ngày **lúc agent đang tắt và không có mạng** thì chính sách hết hạn sớm (không có gì để so). Chưa báo riêng cho phụ huynh khi máy vừa qua giai đoạn chỉ nhắc |

## 4. Mục 5: đặc tả chức năng

### F1. Quản lý thời gian sử dụng

| Mã | Mức | Yêu cầu và tiêu chí | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|---|
| F1.1 | BẮT BUỘC | Hạn mức theo ngày, riêng ngày thường và cuối tuần. Đặt quota 3 phút, hệ thống khóa đúng hạn | Đạt | Quota bảy giá trị T2 đến CN, kiểu "giống nhau mọi ngày" hoặc "khác theo ngày" (`schemas.PolicyIn.daily_quota`, `quota_mode`); `agent/policy.py` (`quota_for`, `evaluate`); web màn "Quota và lịch tuần", màn "Đã hết giờ hôm nay"; test `test_blocks_device_when_quota_used_up`, `test_quota_follows_the_weekday`, `test_zero_quota_day_blocks_everything` **Khóa máy thật (21/11/2026, `run --enforce`):** `enforce_windows.WindowsActions` gọi `LockWorkStation` ngay khi quyết định là khóa cả máy; trẻ mở khóa mà vẫn bị chặn thì có 20 giây (`RELOCK_SECONDS`) đọc lý do ở cửa sổ Đồng hồ (Tray tự mở, có nút xin thêm giờ) rồi khóa lại. Test `test_a_device_block_locks_the_machine_at_once`, `test_unlocking_while_still_blocked_gives_time_to_read_why_then_locks_again`, `test_a_device_lock_opens_the_clock_with_the_reason_and_a_way_to_ask_for_time` | Quota 3 phút thì khóa ở phút thứ 4, vì có 60 giây ân hạn của F1.4. **Chưa thử khóa thật trên máy** (đã có script thử tay). Trên web, nút "Dùng hết quota hôm nay" mô phỏng được màn khóa |
| F1.2 | BẮT BUỘC | Lịch tuần cho phép/khóa độ phân giải 30 phút (ma trận 7×48). Ngoài khung cho phép, khóa trong 5 giây | Một phần | Khung giờ khóa theo phút, chọn ngày, qua nửa đêm (`policy._is_active`, `_windows`); web `ScheduleEditor.tsx`, thanh "Hôm nay sẽ như thế này"; test `test_lock_schedule_blocks_device_inside_window`, `test_overnight_lock_covers_evening_and_early_morning_of_a_selected_day` | Biểu diễn là **danh sách khung giờ khóa**, không phải ma trận 7×48 kiểu "cho phép" (diễn đạt được mọi ma trận và mịn hơn, cần giải thích). Chu kỳ lấy mẫu **đã giảm xuống 3 giây (21/11/2026)**, nên quyết định khóa có trong tối đa khoảng 3 giây, dưới mốc 5 giây; một lần lấy mẫu tốn 0,33 ms CPU (0,011% một lõi); test `test_run_samples_often_enough_to_lock_within_5_seconds`. Khóa thật có từ 21/11/2026 với `run --enforce` (xem F1.1) |
| F1.3 | BẮT BUỘC | Đếm thời gian thực: không tính khi máy khóa hoặc không thao tác quá 5 phút. Sai số ≤ ±30 giây mỗi giờ so với đồng hồ bấm tay | Một phần | `agent/sensors/windows.py` (`GetLastInputInfo`), `config.idle_seconds = 300`, `agent.record_sample`, `MAX_GAP_TICKS = 3` (máy ngủ đông không bị tính nhiều giờ). **Màn hình khóa (21/11/2026):** cảm biến hỏi tên bàn làm việc đang nhận bàn phím (`OpenInputDesktop`; khác "Default" hoặc không mở được là đang khóa), thêm dự phòng `lockapp`/`logonui`; lúc khóa không tính giờ ngay, không chờ 5 phút. Test `test_idle_time_is_not_counted`, `test_a_long_gap_between_samples_is_capped`, `test_active_time_is_counted_per_app`, `test_a_locked_screen_is_not_counted_even_right_after_locking`, `test_the_machine_counts_as_locked_when_input_is_not_on_the_default_desktop` | Màn hình khóa **chưa thử bằng Win+L thật** (đã có script thử tay). Sai số mới có số đo gián tiếp (báo cáo mạng, M5: đếm 90,0 giây trong cửa sổ 90 giây thật, lượng tử hóa theo chu kỳ lấy mẫu 10 giây), **chưa đo một giờ liên tục** bằng đồng hồ bấm tay |
| F1.4 | BẮT BUỘC | Cảnh báo trước 10, 5 và 1 phút; ân hạn 60 giây để lưu bài. Quan sát trong demo D1 | Đạt | **Đã làm 21/11/2026.** `policy.evaluate` luôn cảnh báo ở mốc 10, 5, 1 phút (`WARNING_MINUTES`) cho cả hết quota lẫn giờ khóa sắp tới, cái nào gấp hơn thì nói cái đó; `reminderMinutes` của phụ huynh chỉ thêm một mốc sớm hơn. Hết quota thì còn 60 giây dùng máy để lưu bài, tới giờ khóa thì 60 giây đầu khung là ân hạn (`GRACE_SECONDS`), rồi mới khóa. `Decision.warning` cho biết mốc hiện tại (0 là ân hạn), Tray báo **một lần mỗi mốc** chứ không báo lại mỗi phút. Test `test_quota_warnings_step_through_10_5_and_1_minutes`, `test_lock_warnings_step_through_10_5_and_1_minutes`, `test_running_out_of_quota_gives_60_seconds_to_save_work_then_locks`, `test_the_early_morning_part_of_an_overnight_lock_has_no_grace`, Tray `test_each_warning_milestone_pops_up_once_even_though_the_minutes_keep_changing` | Chưa quan sát trên khay Windows thật (test thay hàm báo). Bản mô phỏng trên web (`selectors.activeReminder`) vẫn chỉ có một mốc nhắc. Ngày quota 0 không có ân hạn (không có gì để lưu) |
| F1.5 | BẮT BUỘC | Chống chỉnh đồng hồ hệ thống. Lùi đồng hồ 3 giờ: quota không tăng, sự kiện bị ghi nhận | Đạt | **Đã làm 21/11/2026.** Agent dùng "giờ thật" = giờ máy + độ lệch (`Clock.offset`, lưu trong SQLite nên khởi động lại vẫn giữ). Mỗi lần lấy mẫu, `Agent.watch_clock` so giờ thật với `time.monotonic()`: lệch quá 5 giây là giờ máy vừa bị đổi, độ lệch được nới đúng bằng cú nhảy nên "hôm nay" và khung giờ ngủ không đổi. Mỗi heartbeat, `Agent.align_with_server` đối chiếu `serverTime` (cộng nửa thời gian đi về, kiểu Cristian); lệch thêm quá 60 giây (đổi giờ lúc agent tắt) thì ghi sự kiện. Sự kiện xếp hàng trên máy, gửi kèm heartbeat (`clockChanges`), máy chủ ghi dòng nhật ký "Giờ máy bị đổi"; phụ huynh thấy trong nhật ký, trẻ thấy cùng dòng ở Màn hình minh bạch (`clockChanges`, thẻ "Giờ máy" của Tray). Test `test_turning_the_clock_back_3_hours_gives_no_extra_time_and_is_recorded`, `test_pushing_the_clock_past_midnight_does_not_start_a_new_day`, `test_turning_the_clock_back_out_of_bedtime_keeps_the_device_locked`, `test_server_time_catches_a_clock_changed_while_the_agent_was_off`, e2e `test_turning_the_clock_back_3_hours_is_caught_logged_for_the_parent_and_shown_to_the_child`, server `test_a_clock_change_reported_by_the_agent_is_logged_for_the_parent_and_shown_to_the_child` | Giới hạn: đổi giờ lúc agent tắt **và** mất mạng thì chỉ bắt được ở lần kết nối máy chủ đầu tiên. Chưa thử bằng cách đổi giờ Windows thật (test thay hàm lấy giờ của `Clock`) |
| F1.6 | NÊN CÓ | Ngân sách theo nhóm ứng dụng (học tập không giới hạn, trò chơi 45 phút). Hai bộ đếm độc lập | Một phần | Giới hạn **theo từng ứng dụng** (`AppEntryIn.rule = limit`, `limit_minutes`; `policy._app_block`; test `test_app_limit_blocks_when_reached`), mỗi ứng dụng một bộ đếm độc lập | Chưa có ngân sách theo **nhóm** |
| F1.7 | CÓ THÌ TỐT | Thưởng giờ khi hoàn thành nhiệm vụ | Chưa | Cho thêm giờ thủ công | Xem mục 2 |

### F2. Lọc và kiểm soát ứng dụng/website

| Mã | Mức | Yêu cầu và tiêu chí | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|---|
| F2.1 | BẮT BUỘC | Kiểm soát ứng dụng theo danh sách cho phép/chặn, đối chiếu tên tiến trình **kèm SHA-256 của tệp thực thi**. Đổi tên `notepad.exe` thành `game.exe` vẫn nhận đúng | Đạt | Quy tắc cho phép/giới hạn/chặn theo mã ứng dụng (= tên chương trình viết thường): `AppEntryIn`, `policy._app_block`, `sensors.app_name`. **SHA-256 (21/11/2026):** agent băm tệp .exe đang mở (`apphash.FileHasher`, nhớ theo đường dẫn, thời điểm sửa, kích thước); trùng mã băm của một ứng dụng trong chính sách thì là ứng dụng đó dù tệp tên gì (`Agent.identify`), giờ dùng và quy tắc tính cho ứng dụng thật. Mã băm mới gửi kèm heartbeat (`appHashes`), máy chủ học vào `apps[].sha256` (tối đa 10 mã mỗi ứng dụng, `policy.learn_app_hashes`); phụ huynh lưu từ trang cũ không làm mất mã đã học (`keep_learned_hashes`). Tệp ngụy trang (trò chơi đổi tên thành `explorer.exe`) không núp được sau danh sách bảo vệ (`disguised`). Test `test_the_real_notepad_copied_to_game_exe_is_still_notepad`, `test_renaming_a_blocked_game_to_notepad_does_not_get_past_the_block`, `test_a_disguised_game_cannot_hide_behind_the_protected_list`, server `test_the_server_learns_each_programs_fingerprint_from_the_heartbeat`, `test_saving_from_a_stale_dashboard_never_drops_learned_fingerprints`, e2e `test_the_server_learns_a_games_fingerprint_and_a_renamed_copy_is_still_blocked` | Máy chủ chỉ biết mã băm của một ứng dụng sau khi nó đã chạy dưới tên thật ít nhất một lần trên máy nào đó của trẻ. Tệp lớn hơn 512 MB không băm (nhận theo tên). Sửa một byte trong tệp là ra mã băm mới (thành "ứng dụng mới" để phụ huynh phân loại) |
| F2.2 | BẮT BUỘC | Khi chặn: kết thúc tiến trình và hiện cửa sổ giải thích lý do, không im lặng | Đạt | **Giải thích lý do:** Tray hiện lý do nhắc/chặn (`decision.reason`), web có `AppBlockedWindow.tsx`, `SiteBlockedWindow.tsx`. **Kết thúc tiến trình (21/11/2026, `run --enforce`):** `enforce_windows.WindowsActions` gửi `WM_CLOSE` để ứng dụng đóng êm, quá 5 giây (`CLOSE_GRACE_SECONDS`) vẫn chạy thì `TerminateProcess`; chỉ tiến trình trong phiên của trẻ, không bao giờ đóng danh sách bảo vệ (`PROTECTED`: Explorer, Task Manager, màn hình khóa, terminal, chính agent). Mỗi lần chặn mới, Tray mở cửa sổ "Ứng dụng bị chặn" đúng một lần (`Agent.blocked_app`, `tray/ui.BlockedAppWindow`). Test `test_a_blocked_app_is_asked_to_close_first_and_only_ended_after_the_grace`, `test_protected_programs_and_device_locks_never_close_anything`, `test_the_real_win32_calls_find_and_end_a_process_in_this_session`, `test_the_reason_window_opens_once_for_each_new_block_but_not_for_an_old_one`; đã thử tay `WM_CLOSE` trên một cửa sổ thật (tiến trình tự thoát, mã 0) | Chưa chạy trọn vòng agent + Tray + một ứng dụng thật bị chặn. Đổi tên tệp để lách vẫn được cho tới khi có SHA-256 (B3) |
| F2.3 | BẮT BUỘC | Lọc website bằng DNS proxy cục bộ `127.0.0.1:53`, chặn tên miền và mọi tên miền con. Chặn ≥ 95% trong bộ 50 tên miền; 0 dương tính giả trên 20 tên miền giáo dục | Chưa | Chính sách có `domainMode` (chặn danh sách hoặc chỉ cho phép) và `domains`, server chuẩn hóa tên miền (`schemas.normalize_domain`, test `test_domains_are_normalized_and_deduplicated`). Web mô phỏng chặn bằng `selectors.isDomainBlocked`, **đã sửa ngày 17/11/2026 sang khớp theo ranh giới nhãn** (`isSameOrSubdomain`): `www.facebook.com` bị chặn khi danh sách có `facebook.com`, còn `box.com` không bị chặn khi danh sách có `x.com`; chạy bộ 90 tên miền: chặn đúng 50/50, 0/40 chặn nhầm (trước khi sửa là 30/50, xem `03-bo-du-lieu-kiem-thu.md`); test trong `selectors.test.ts` | **Không có DNS proxy** (lát 5): đây mới là mô hình trên web, agent chưa lọc tên miền thật. Bộ lọc của DNS proxy sẽ dùng cùng thuật toán |
| F2.4 | BẮT BUỘC | Hạ tầng phân loại 6 nhóm (giáo dục, giải trí, mạng xã hội, trò chơi, không phù hợp lứa tuổi, chưa phân loại); chính sách mặc định cho trẻ 6–11 tuổi. Bảng phân loại nộp kèm, tối thiểu 200 mục | Chưa | Ứng dụng có 7 nhóm riêng (Trò chơi, Công cụ, Học tập, Giải trí, Liên lạc, Sáng tạo, Chưa phân loại), và **tên miền không có nhóm** | Cần 6 nhóm cho tên miền, chính sách mặc định 6–11 tuổi, và bảng ≥ 200 mục. **Có nháp bảng 200+ mục** ở `docs/du-lieu-kiem-thu/phan-loai-ten-mien.csv` |
| F2.5 | BẮT BUỘC | Cưỡng chế SafeSearch bằng bản ghi DNS. Kiểm chứng bằng `nslookup` và trình duyệt | Chưa | Không | Cần DNS proxy trả CNAME `forcesafesearch.google.com` cho các tên miền tìm kiếm |
| F2.6 | NÊN CÓ | Đối phó DNS-over-HTTPS: chặn điểm cuối DoH phổ biến, NXDOMAIN cho tên miền canary, khuyến nghị chính sách trình duyệt. Bật DoH trong Chrome: nêu kết quả và cách xử lý | Chưa | Chỉ có phân tích lý thuyết trong báo cáo kỹ thuật mạng (nháp) | Cần DNS proxy |
| F2.7 | NÊN CÓ | Chặn cấu hình lại DNS thủ công. Đổi DNS sang 8.8.8.8: chứng minh vẫn bị chặn hoặc giải thích giới hạn | Chưa | Giải thích giới hạn và hướng xử lý trong báo cáo kỹ thuật mạng và `05-van-dap.md` | Cần DNS proxy cộng quy tắc tường lửa hoặc WFP |
| F2.8 | CÓ THÌ TỐT | Proxy HTTP/HTTPS cục bộ hoặc WFP | Chưa | Không | Xem mục 2 |

Quy định về dữ liệu kiểm thử: **đã tuân thủ**. Dữ liệu mẫu của dự án chỉ dùng tên miền `.example`; bộ dữ liệu soạn kèm chỉ dùng miền công khai an toàn, không có nội dung người lớn.

### F3. Ghi nhận và báo cáo hoạt động

| Mã | Mức | Yêu cầu và tiêu chí | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|---|
| F3.1 | BẮT BUỘC | Lược đồ sự kiện chỉ gồm `ts, device_id, child_id, type, subject, duration_sec, policy_id`; `type` thuộc 9 giá trị; `subject` là tên ứng dụng hoặc tên miền cấp hai | Đạt | **Máy chủ đã theo lược đồ của đề (21/11/2026):** `models.UsageEvent` có đúng `ts, device_id, child_id, type, subject, duration_sec, policy_id`, thêm hai cột kỹ thuật có giải thích trong `PRIVACY.md` (`client_event_id`, `local_date`); 9 loại ở `event_types.EVENT_TYPES`; `subject` tên miền rút về cấp hai (`event_types.second_level`, có các đuôi hai tầng như `edu.vn`); máy chủ tự ghi `unlock_request` và `override_granted` (`services/event_log.py`); cơ sở dữ liệu cũ tự chuyển (`db._migrate_usage_events`); vẫn nhận dạng cũ của agent và đổi sang dạng mới. `extra="forbid"` từ chối mọi trường lạ. Test `test_the_table_holds_exactly_the_fields_of_the_assignment`, `test_new_format_events_are_stored_as_sent_and_domains_cut_to_the_second_level`, `test_the_server_logs_requests_and_granted_overrides_as_events`, `test_an_old_events_table_is_converted_in_place` **Agent gửi dạng mới (21/11/2026):** `app_stop` kèm `duration_sec`, `blocked_app`, `locked` và `quota_warning` với `subject` là mã ngắn (`Decision.cause`), mỗi sự kiện mang `policy_id`; hàng đợi cũ trong sổ tay tự chuyển (`LocalStore._migrate_outbox`). Test `test_each_block_is_sent_once_and_carries_no_minutes`, `test_each_warning_milestone_is_sent_once_as_a_quota_warning`, `test_an_old_outbox_is_converted_and_keeps_its_unsent_events` | Cố ý không gửi `app_start` (dữ liệu tối thiểu, lý do trong `PRIVACY.md`). `domain_query` và `blocked_domain` chờ DNS proxy (lát 5). Dữ liệu tên miền cũ (trước khi chuyển) chưa rút về cấp hai |
| F3.2 | BẮT BUỘC | Dashboard: biểu đồ theo ngày và tuần, **top 10 ứng dụng, top 10 tên miền, số lần bị chặn**, danh sách yêu cầu của trẻ | Đạt | `services/reports.py` (`build_dashboard`); web Tổng quan, Báo cáo (7 và 30 ngày, ống xếp chồng 4 nhóm, so với kỳ trước), danh sách yêu cầu (`Requests.tsx`); top 10 (`reports.TOP_LIMIT`, `selectors.TOP_LIMIT`). **Số lần bị chặn (21/11/2026):** agent gửi một sự kiện `blocked_app` mỗi lần mở ứng dụng bị chặn và `locked` mỗi đợt máy bị khóa (qua hàng đợi gửi bù, không trùng); máy chủ đếm theo ngày (`reports.blocked_by_day`), web có thẻ "Bị chặn hôm nay" (Tổng quan), "Số lần bị chặn" (Báo cáo 7/30 ngày) và cùng con số trên Màn hình minh bạch của trẻ. Test `test_blocks_are_counted_for_the_parent_and_the_child_sees_the_same_numbers`, `test_each_block_is_sent_once_and_carries_no_minutes`, e2e `test_blocks_on_the_childs_machine_show_up_as_a_count_for_both_sides` | Chưa tách số lần theo ứng dụng. Ở chế độ bấm thử (máy chủ giả) con số lấy từ dữ liệu mẫu, Công cụ demo chưa cộng thêm |
| F3.3 | BẮT BUỘC | Màn hình "Hôm nay em đã dùng gì" cho trẻ, cùng dữ liệu, ngôn ngữ đơn giản, có hình | Đạt | Web `TransparencyView.tsx` ("Màn hình minh bạch"), Tray `TransparencyWindow`; **cùng một hàm** `build_dashboard` cho `/reports` và `/transparency`; test `test_the_childs_transparency_screen_shows_exactly_what_the_parent_sees`, e2e `test_what_the_tray_shows_as_transparency_is_what_the_parent_sees_and_includes_the_parents_own_views` | Tên màn là "Màn hình minh bạch" (đề gọi "Hôm nay em đã dùng gì"); nên ghi chú tương ứng trong báo cáo |
| F3.4 | BẮT BUỘC | Lưu 90 ngày có tác vụ tự xóa; nút "Xóa toàn bộ dữ liệu của con tôi" xóa cả server và bộ đệm agent | Đạt | `retention.py` (`purge_loop`, mỗi giờ), `routers/children.py` (`delete_child_data`), agent `commands.apply_command` và `store.wipe_collected`; test `test_retention_purges_usage_older_than_90_days_and_says_so_in_the_audit`, `test_delete_all_data_clears_server_side_now_and_queues_the_device_command`, `test_delete_data_wipes_local_data_before_anything_is_uploaded`, e2e `test_deleting_all_data_beats_minutes_that_were_still_waiting_to_be_sent` | Lưu ý: tự động chỉ xóa `usage_events`; `requests`, `audit`, `commands` giữ lâu hơn (ghi ở `workflow.md` mục 7). Nên nói rõ lý do giữ nhật ký (để trẻ thấy) |
| F3.5 | BẮT BUỘC | `PRIVACY.md` dạng bảng dữ liệu, mục đích, thời hạn, người xem; thêm bản cho trẻ đọc | Một phần (có nháp) | Nội dung gốc đã có ở `web/src/content/policy.ts` và màn Chính sách | **Có nháp** `docs/PRIVACY.md` gồm bản người lớn và bản cho trẻ; nhóm duyệt |
| F3.6 | NÊN CÓ | Xuất báo cáo tuần ra PDF hoặc CSV | Chưa | Không có nút xuất | Nhỏ đến vừa. CSV rẻ nhất (dữ liệu có sẵn ở `/reports`) |
| F3.7 | CÓ THÌ TỐT | Nhắc nghỉ mắt 20-20-20 | Chưa | Không | Xem mục 2 |

### F4. Agent, bảng điều khiển và cấu hình từ xa

| Mã | Mức | Yêu cầu và tiêu chí | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|---|
| F4.1 | BẮT BUỘC | Mô hình dữ liệu 1 phụ huynh : n trẻ : m thiết bị | Đạt | `models.py` (`Account` có nhiều `Child` có nhiều `Device`, xóa theo tầng); test `test_pairing_for_an_existing_child_adds_a_second_device`, `test_another_account_cannot_see_or_touch_my_children_and_devices` | Lưu ý: lệnh và "cộng giờ" chỉ gửi tới **máy đầu tiên** của trẻ (`services/devices.primary_device`); máy thứ hai vẫn nhận chính sách qua heartbeat |
| F4.2 | BẮT BUỘC | Thay đổi chính sách có hiệu lực trong 60 giây; lệnh khẩn (khóa ngay, cộng giờ) trong 5 giây | Đạt | Heartbeat 60 giây cộng chuông WebSocket (chính sách và cộng giờ tới máy trong khoảng 1 giây); e2e `test_parent_edits_reach_the_agent_through_the_bell`. **Khóa ngay và mở khóa đã có từ 21/11/2026** (xem P3): e2e `test_lock_now_from_the_parent_locks_the_running_agent_within_5_seconds` đo 0,375 đến 0,422 giây | Đo trên loopback (báo cáo mạng, M4.3: có chuông p50 0,375 s, p95 0,392 s). Khóa màn hình thật có từ 21/11/2026 khi chạy `run --enforce` (xem F1.1) |
| F4.3 | BẮT BUỘC | Chính sách đánh số phiên bản và có ký hiệu toàn vẹn (HMAC hoặc chữ ký) để agent từ chối chính sách bị sửa | Đạt | Có số phiên bản (`Policy.version`, ETag, `policy_stale`). **Ký HMAC-SHA256 từ 21/11/2026:** khóa riêng từng máy = HMAC(`OGK_SECRET_KEY`, mã máy) (`integrity.device_key`), `GET /policy/agent` kèm `signature` trên JSON chuẩn hóa, agent lấy khóa qua `GET /policy/agent/key`. Agent kiểm hai lần: lúc tải về (sai thì từ chối, giữ bản cũ) và mỗi lần ra quyết định (bản trong sổ tay bị sửa thì khóa máy, báo lý do, tải lại bản đúng). Test `test_the_shared_sample_vector` (cùng vectơ mẫu ở hai bên), `test_a_policy_with_a_bad_signature_is_refused_and_the_old_one_kept`, `test_editing_the_policy_in_the_local_notebook_locks_until_the_real_one_is_back`, e2e `test_a_hand_edited_policy_in_the_notebook_is_caught_and_replaced_by_the_signed_one` | Khóa nằm cùng tệp `agent.db` mà trẻ còn ghi được: trẻ thay được cả khóa lẫn chữ ký thì vẫn qua mặt được, cho tới khi có ACL (C2) và DPAPI (C6). Máy chưa có khóa (ghép nối trước 21/11) tin tạm bản đang giữ cho tới lần đồng bộ đầu |
| F4.4 | BẮT BUỘC | Nhật ký kiểm toán mọi thay đổi: ai, lúc nào, **từ IP nào**, giá trị cũ và mới. Trẻ xem được (NT5) | Đạt | `audit.py` (`record`), `services/policy.audit_changes`, `routers/audit_log.py`, web `AuditLog.tsx`; **ghi cả việc phụ huynh xem báo cáo trước khi trả dữ liệu**; trẻ xem ở Màn hình minh bạch; test `test_parent_viewing_the_report_is_logged_and_the_child_can_see_it`, `test_saving_policy_bumps_version_writes_audit_and_queues_a_command` | IP của phụ huynh đã lưu từ 17/11/2026 (`audit.current_ip`, cột `audit.ip`; chỉ phụ huynh thấy, không lưu IP máy trẻ; hiện ở cột IP của màn Nhật ký truy cập trên web qua `/sync/parent`, gói `/sync/device` của máy trẻ không có; test `test_audit_ip.py`). **Giá trị cũ → mới** có cho mọi thay đổi chính sách từ 17/11/2026 (`policy.audit_changes`): chế độ và từng ngày quota, lịch và nhắc trước, quy tắc/nhóm/khung giờ của từng ứng dụng, chế độ và từng tên miền thêm/bỏ, báo ứng dụng mới; trẻ thấy cùng chi tiết trong Màn hình minh bạch; test `test_policy_audit.py`; **chú thích:** khi sửa thông tin trẻ, năm sinh chỉ ghi giá trị mới (tên ghi cũ → mới) |
| F4.5 | NÊN CÓ | Gỡ cài đặt hợp pháp: nhập mật khẩu phụ huynh trên máy trẻ, có ghi sự kiện gỡ | Một phần (lệch có chủ ý) | Trẻ **tự gỡ** (`POST /devices/self/uninstall`, `agent.uninstall`, nút "Gỡ Giờ Xanh" ở Tray) hoặc gửi yêu cầu thu hồi; việc gỡ được ghi nhật ký ("Gỡ app") | Không đòi mật khẩu phụ huynh, vì theo Quy định 4 trẻ phải tự rút được. Cần bảo vệ lựa chọn này (mục 7) |
| F4.6 | CÓ THÌ TỐT | Tạm nghỉ của phụ huynh 2 giờ, có ghi log | Chưa | Không | Xem mục 2 |

### F5. Bảo mật và quyền riêng tư (yêu cầu tối thiểu)

| Mã | Hạng mục | Tình trạng | Đã có (bằng chứng) | Còn thiếu |
|---|---|---|---|---|
| F5.1 | Xác thực phụ huynh: Argon2id hoặc scrypt; tối thiểu 10 ký tự; khóa 15 phút sau 5 lần sai; giới hạn theo IP; TOTP là điểm cộng | Đạt | scrypt `n=2^14, r=8, p=1` với muối riêng (`security.hash_password`), so sánh thời gian không đổi, một thông điệp lỗi chung, băm giả khi không có tài khoản; giới hạn 300 yêu cầu mỗi phút mỗi IP (`RateLimitMiddleware`); **mật khẩu tối thiểu 10** (`schemas.MIN_PASSWORD_LENGTH` cho `RegisterIn` và `ResetPasswordIn`; web `validation.MIN_PASSWORD_LENGTH`; test `test_register_validation_messages_match_the_web_app`, `test_the_reset_password_must_also_have_at_least_ten_characters`, `validation.test.ts`); **khóa sau 5 lần sai trong 15 phút** (`main.py`, `login_failures`; test `test_repeated_failed_logins_are_throttled`, `test_four_wrong_passwords_do_not_lock_and_a_right_one_clears_the_count`) | Chưa có TOTP (điểm cộng, ở mục 2). **Nói thật khi vấn đáp:** (a) khóa tính theo **chuỗi gõ vào**, nên tên đăng nhập và số điện thoại của cùng một tài khoản là hai khóa riêng; (b) cửa sổ trượt 15 phút nên khóa tối đa 15 phút tính từ lần sai đầu, các lần sai cách xa nhau thì mở sớm hơn; (c) chưa có test chứng minh hết khóa sau 15 phút; (d) bộ đếm nằm trong RAM |
| F5.2 | Phiên: cookie HttpOnly, Secure, SameSite=Lax; 12 giờ; đăng xuất hủy phiên phía máy chủ; chống CSRF mọi thao tác ghi | Một phần (lệch có chủ ý) | Hạn 12 giờ (`OGK_TOKEN_HOURS`); JWT HS256 mang `token_epoch` nên đổi mật khẩu thì mọi phiên cũ mất hiệu lực; test `test_forgot_password_flow_and_old_sessions_are_logged_out` | Dùng **Bearer JWT lưu ở `localStorage`**, không phải cookie. Đăng xuất chỉ xóa token ở trình duyệt, **không có hủy phiên phía máy chủ**. Không dùng cookie nên không có CSRF, nhưng đề đòi cả hai. Xem mục 7 |
| F5.3 | Kênh truyền: TLS 1.2+; agent ghim chứng chỉ và từ chối khi không khớp | Một phần | Máy chủ chạy TLS bằng Uvicorn `--ssl-*` hoặc reverse proxy (README server); `agent/api.py` dùng `httpx` kiểm tra chứng chỉ theo kho CA hệ thống | **Agent chưa ghim chứng chỉ.** TLS không bật sẵn |
| F5.4 | Định danh thiết bị: access token 15 phút + refresh; gắn `device_id`; danh sách thu hồi khi gỡ | Một phần | Token ngẫu nhiên `ogk_...`, chỉ lưu SHA-256 (`security.hash_secret`), gắn thiết bị (`deps.current_device`), thu hồi bằng trạng thái (`active_device` trả 403); test `test_a_revoked_device_cannot_keep_a_websocket_open`, `test_agent_is_rung_the_moment_the_device_stops_being_managed` | **Chưa có access 15 phút và refresh.** Một token dài hạn đến khi thu hồi |
| F5.5 | Dữ liệu lưu trữ: AES-GCM cho trường nhạy cảm; khóa từ biến môi trường hoặc DPAPI, không hardcode; băm bí mật thiết bị | Một phần | Bí mật thiết bị và OTP lưu dạng băm; khóa ký lấy từ `OGK_SECRET_KEY` | **Chưa có AES-GCM.** `config.py` vẫn có giá trị mặc định `dev-only-change-me-...` cho chế độ dev, nhưng từ 17/11/2026 server **từ chối khởi động** khi không bật dev mà vẫn dùng khóa đó (`Settings.check_secret_key`; test `test_config.py`). Chưa dùng DPAPI |
| F5.6 | Phân quyền: ba vai trò parent, child-view, admin; kiểm tra quyền sở hữu ở tầng truy vấn chống IDOR | Một phần | `deps.owned_child`, `owned_device` (không thuộc thì 404); token phụ huynh và token thiết bị tách bạch (`current_account` từ chối `ogk_`); test `test_another_account_cannot_see_or_touch_my_children_and_devices`, `test_snapshot_needs_the_right_kind_of_token` | Vai trò **suy ra từ loại token**, chưa là dữ liệu; **chưa có `admin`** |
| F5.7 | Đặc quyền cục bộ: tài khoản trẻ không thuộc Administrators; thư mục cấu hình đặt ACL chỉ SYSTEM và Administrators được ghi | Chưa | Không | Hiện dữ liệu agent ở `%LOCALAPPDATA%\OGK-Agent`, **trẻ đọc và ghi được** (README agent đã ghi là rủi ro). Cần lát 4 (ProgramData cộng ACL) |
| F5.8 | Mô hình mối đe dọa: STRIDE ≥ 8 mối, gồm "chính trẻ là người tấn công" và "bị lạm dụng để theo dõi người lớn" | Một phần (có nháp) | Không có tài liệu nào trước đó | **Có nháp** `docs/THREATMODEL.md` (bảng STRIDE hơn 8 mối cộng checklist ASVS); nhóm duyệt |
| F5.9 | Chống lạm dụng: không có chế độ ẩn; nếu không hiển thị được biểu tượng, agent phải tự dừng; nêu phạm vi sử dụng hợp pháp | Đạt | Tray luôn hiện, **không có nút ẩn hay thoát**; trẻ thu hồi hoặc gỡ được ngay; nội dung đồng thuận nêu rõ thu gì và không thu gì. **Agent tự dừng khi không có Tray (21/11/2026):** mỗi yêu cầu có mã bí mật tới cổng nội bộ đánh dấu Tray còn chạy (`Agent.note_tray`); quá 60 giây không thấy (`TRAY_GRACE_SECONDS`) thì `Agent.tray_ok` dừng lấy mẫu và heartbeat, gỡ mọi chặn (`actions.release`); Tray chạy lại là làm tiếp, thời gian dừng không bị tính bù. Cố ý không có cờ dòng lệnh để tắt. Test `test_without_the_tray_for_60_seconds_the_agent_pauses_and_lets_go_of_every_block`, `test_while_paused_the_run_loop_neither_samples_nor_talks_to_the_server`, `test_only_a_request_with_the_secret_counts_as_the_tray_being_alive`. Phạm vi sử dụng hợp pháp ở `PRIVACY.md` mục 1 | "Hiển thị được" đang hiểu là tiến trình Tray còn chạy và hỏi agent; chưa kiểm biểu tượng có thật sự nằm trên khay. Trẻ tắt Tray bằng Task Manager thì thoát được quản lý, tương đương tự gỡ app (trẻ luôn được tự gỡ); phụ huynh thấy máy "Ngoại tuyến" |

## 5. Mục 6: hạng mục kỹ thuật hệ thống và mạng

"Thiếu mục nào trừ điểm mục đó." Báo cáo `BaoCaoKyThuatMang.pdf` đã được soạn đủ sáu mục, **đánh dấu rõ chỗ nào là thiết kế, nguyên mẫu hay đo thật**; số liệu thô (từng mẫu) ở `docs/ky-thuat-mang/du-lieu-do/`. Kết quả: M2 và M5 đạt; M1, M3, M4, M6 một phần, vì thiếu ảnh Wireshark và DNS proxy trong agent, chưa thử VPN, USB, Safe Mode, và agent chưa đối chiếu giờ máy chủ.

| Mã | Yêu cầu | Tình trạng | Có gì | Còn thiếu |
|---|---|---|---|---|
| M1 | Sơ đồ luồng gói tin khi trẻ mở trang bị chặn, kèm ảnh Wireshark hoặc tcpdump | Một phần | Sơ đồ và 7 bước (trình duyệt, stub resolver, DNS proxy, tra danh sách, phản hồi); **nhật ký gói tin của nguyên mẫu DNS proxy**, giải mã từng byte, đo trên loopback (tên bị chặn: proxy trả NXDOMAIN ngay và không gửi gì ra mạng); một phiên trao đổi thật với 8.8.8.8 làm mốc | **Chưa có ảnh Wireshark** (cần quyền quản trị và Npcap) và chưa có DNS proxy trong agent; năm bước chụp đã ghi ở M1.3 của báo cáo mạng |
| M2 | Bảng so sánh hosts, DNS proxy, proxy HTTP(S), WFP theo 5 tiêu chí; nêu rõ vì sao chọn phương án chính | Đạt | Bảng 4 phương án × 5 tiêu chí và 4 lý do chọn DNS proxy, kèm số đo: trên bộ 90 tên miền, khớp chính xác (kiểu hosts) chặn đúng 30/50, khớp theo nhãn (kiểu DNS proxy) 50/50 và không chặn nhầm; một chặng proxy thêm khoảng 0,5 ms | Proxy HTTP(S) và WFP chỉ là phân tích, chưa dựng để đo; cần nhóm đọc và đồng ý lập luận |
| M3 | Tối thiểu 7 kỹ thuật vượt rào, mỗi kỹ thuật: mô tả, **kết quả thử nghiệm thực tế**, biện pháp đối phó hoặc lý do chấp nhận | Một phần | 9 kỹ thuật, mỗi kỹ thuật có mô tả, thử nghiệm và đối phó. **5 có thử nghiệm thật** bằng tiến trình không quyền quản trị (đổi DNS: ghi registry bị từ chối nhưng hỏi thẳng 1.1.1.1 và 9.9.9.9 vẫn được; DoH 145,6 ms; DoT 221,0 ms; vào thẳng bằng IP 186,3 ms; kết thúc tiến trình: agent không tự sống lại, ngoại tuyến sau 167 giây), 2 kiểm tra chỉ đọc (Safe Mode, tài khoản khác), 2 chỉ phân tích (VPN, USB) | Chưa thử VPN, khởi động từ USB và khởi động Safe Mode; các thử nghiệm đo từ phía tiến trình thường, chưa với agent chặn thật (chưa có) |
| M4 | CPU/RAM của agent lúc rảnh và cao điểm; độ trễ DNS p50/p95 có và không có agent; độ trễ áp dụng chính sách. Mỗi phép đo ≥ 30 mẫu | Một phần | **Đo thật:** CPU và RAM của agent thật (60 mẫu mỗi chế độ: rảnh 0,05% một lõi và 39,0 MB; cao điểm giả lập 5,2% và 38,8 MB); độ trễ áp dụng chính sách (30 mẫu mỗi chế độ: có chuông p50 0,375 giây, p95 0,392 giây (n = 30); chỉ heartbeat p50 28,6 giây, p95 56,3 giây, từ 1,0 đến 58,8 giây (n = 30)); độ trễ DNS trên nguyên mẫu (180 mẫu mỗi đường: hỏi thẳng p50 52,5 ms, qua nguyên mẫu 53,3 ms; chi phí riêng của proxy 0,53 ms p50 trên loopback) | Độ trễ DNS **có agent thật** cần DNS proxy; "cao điểm" là tải giả lập; một máy, loopback |
| M5 | Ba kịch bản: mất mạng, máy chủ ngừng, agent bị kết thúc: hành vi mong đợi, thực tế, thời gian phục hồi | Đạt | Ba kịch bản chạy thật với agent và máy chủ thật: mất mạng 90 giây (đồng bộ lại sau 10,3 giây, không mất không trùng); máy chủ ngừng 90 giây (chuông nối lại sau 9,4 giây, đồng bộ sau 24,4 giây, không mất không trùng); agent bị kết thúc (không tự sống lại, dashboard ngoại tuyến sau 167 giây, chạy lại trực tuyến sau 1,0 giây) | Mất mạng mô phỏng bằng bộ chuyển tiếp TCP, không rút cáp thật; chưa có tự khởi động lại (Service Recovery, lát 4) |
| M6 | Chống lệch và chống chỉnh đồng hồ: đồng hồ đơn điệu, đối chiếu giờ máy chủ mỗi nhịp tim, ngưỡng cảnh báo | Một phần | Đã có: `time.monotonic()` cho quãng thời gian; trần 3 chu kỳ (quan sát thật: máy ngủ 33 phút chỉ cộng 30 giây); múi giờ gia đình tách khỏi múi giờ của máy; `serverTime` trong mỗi heartbeat. **Đã thử thật** lỗ hổng: đổi đồng hồ qua nửa đêm làm mới quota, lùi đồng hồ khỏi khung ngủ thì máy mở. Thiết kế ngưỡng (5, 60, 300 giây) kèm số đo nền (nhiễu đồng hồ p95 1,32 ms; máy thử chậm hơn NTP khoảng 1,02 giây) | **Mã đã có từ 21/11/2026** (xem F1.5: ngưỡng nhảy giờ 5 giây, ngưỡng lệch máy chủ 60 giây, ghi sự kiện). Còn cập nhật `BaoCaoKyThuatMang` cho khớp |

## 6. Phần nhóm làm vượt đề (nên nói khi vấn đáp)

- **Minh bạch ở cả hai phía:** Màn hình minh bạch cho trẻ trên web và trên Tray, cùng một hàm dựng báo cáo; ghi nhật ký **cả việc phụ huynh xem**, ghi trước khi trả dữ liệu.
- **Đồng thuận hai bên:** token thiết bị chỉ cấp khi **trẻ tự gõ hoặc bấm đồng ý**; yêu cầu thu hồi đồng thuận chỉ có đường "xác nhận", duyệt hay từ chối đều trả 409.
- **Chuông WebSocket chỉ báo "có việc"**, dữ liệu và xác nhận vẫn đi qua HTTPS có kiểm tra quyền; mất chuông thì heartbeat vẫn đưa lệnh tới.
- **Độ bền dữ liệu:** hàng đợi sự kiện, khóa chống trùng `client_event_id`, chuyển phút sang hàng đợi và đánh dấu đã báo trong một giao dịch; "xóa trước, gửi sau" để dữ liệu không sống lại.
- **Cổng nội bộ của Tray an toàn hơn mức đề yêu cầu:** mã bí mật cục bộ, từ chối mọi yêu cầu có `Origin` (chống trang web gọi), kiểm tra `Host` (chống DNS rebinding), giới hạn kích thước và thời gian đọc (`agent/local_api.py`).
- **Dữ liệu tối thiểu thật sự:** không đọc tiêu đề cửa sổ, schema từ chối trường lạ.
- **449 test**, trong đó 12 kịch bản e2e chạy agent thật với server thật; 36 wireframe (SVG và PNG); báo cáo kỹ thuật web; tài liệu luồng.

## 7. Những chỗ lệch đề có chủ ý (cần bảo vệ khi vấn đáp)

| Chỗ lệch | Lý do nhóm chọn | Cách bảo vệ ngắn |
|---|---|---|
| Trẻ tự gỡ app, không cần mật khẩu phụ huynh (F4.5) | Quy định 4: ứng dụng dựa trên đồng thuận, trẻ phải rút được; phần mềm không gỡ được là theo dõi lén | Có ghi nhật ký và báo cho phụ huynh; phụ huynh vẫn thấy máy "đã gỡ app". Đề cũng đòi "chống lạm dụng, không có chế độ ẩn" |
| Bearer JWT thay vì cookie (F5.2) | Web và API khác nguồn gốc, token trong header; không có cookie nên không có CSRF | Nêu đánh đổi XSS và đề xuất cookie HttpOnly cộng cờ `SameSite` cộng hủy phiên phía máy chủ nếu làm tiếp |
| Chỉ bản máy tính (quyết định 23/10/2026) | Tập trung trọng tâm hệ thống và mạng | Phải nói thẳng là lệch đề; nếu thầy yêu cầu thì cần làm bố cục co giãn |
| Mã ghép nối 6 số (P1) | Dễ đọc cho trẻ | Bù bằng hạn 10 phút, giới hạn 10 lần mỗi phút mỗi IP, tối đa 5 lần thử; tăng lên 8 ký tự được dễ dàng |
| Lịch dạng danh sách khung giờ (F1.2) | Diễn đạt được mọi ma trận 7×48 và mịn hơn | Chuyển đổi tương đương; ma trận chỉ là cách hiển thị |
| Sự kiện gộp theo phút (F3.1) | Dữ liệu tối thiểu: không cần sự kiện thô từng lần mở | Giữ đủ để tính báo cáo; sự kiện chặn cần bổ sung khi có chặn thật |

## 8. Thứ tự nên làm tiếp

Ký hiệu công sức: **S** dưới nửa ngày, **M** từ một đến ba ngày, **L** hơn ba ngày. Mọi việc **sửa mã** đều phải qua hỏi-đáp Quy định 3 trước. Đợt rà soát đầu (16/11) **không sửa mã nào**; ngày 17/11 đã sửa các việc #1, #2 và #4 sau hỏi-đáp.

**Nhóm 1: sửa nhanh, lấy lại điểm ngay (S)**

| # | Việc | Gỡ lỗ hổng |
|---|---|---|
| 1 | **Đã làm 17/11:** mật khẩu tối thiểu 10 ký tự (server hai chỗ, web, test) | F5.1 |
| 2 | **Đã làm 17/11:** khóa đăng nhập sau 5 lần sai trong 15 phút (`main.py`, test) | F5.1 |
| 3 | **Đã làm 17/11:** top 10 ứng dụng và tên miền (server và web) | F3.2 |
| 4 | **Đã làm 17/11:** khớp tên miền con trong `isDomainBlocked` (theo ranh giới nhãn), kèm test các ca của bộ dữ liệu kiểm thử | F2.3 (mô hình) |
| 5 | **Đã làm 17/11:** `agent/requirements.txt` | Mục 8 |
| 6 | Từ chối `OGK_SECRET_KEY` mặc định khi không ở chế độ dev | F5.5 |
| 7 | **Đã làm 17/11 (IP và giá trị cũ → mới):** ghi IP và giá trị cũ → mới vào nhật ký kiểm toán | F4.4 |
| 8 | **Đã làm 17/11:** dữ liệu mẫu (seed) cho server và tài khoản demo trong README | Mục 8 |

**Nhóm 2: vừa (M)**

| # | Việc | Gỡ lỗ hổng |
|---|---|---|
| 9 | **Đã làm 21/11:** chu kỳ lấy mẫu 3 giây; chuỗi cảnh báo 10/5/1 phút; ân hạn 60 giây | F1.2, F1.4 |
| 10 | **Đã làm 21/11, lát 3 chặn thật:** khóa máy, kết thúc tiến trình, SHA-256 tệp thực thi | F1.1, F2.1, F2.2 |
| 11 | **Đã làm 21/11:** ký HMAC cho chính sách; agent từ chối chính sách không khớp | F4.3 |
| 12 | **Đã làm 21/11:** phát hiện nhảy giờ, đối chiếu `serverTime`, ghi sự kiện | F1.5, M6 |
| 13 | **Đã làm 21/11:** lệnh "khóa ngay" và "mở khóa" | P3, F4.2 |
| 14 | **Đã làm 21/11:** agent tự dừng khi Tray không chạy | F5.9 |
| 15 | Phiên bằng cookie HttpOnly cộng CSRF cộng đăng xuất phía máy chủ | F5.2 |
| 16 | Xuất CSV báo cáo tuần | F3.6 |
| 17 | Điểm cộng rẻ: 20-20-20 và tạm nghỉ 2 giờ | Mục 2 |

**Nhóm 3: lớn (L)**

| # | Việc | Gỡ lỗ hổng |
|---|---|---|
| 18 | **Lát 5, DNS proxy** `127.0.0.1:53`: chặn tên miền con, 6 nhóm, SafeSearch, canary DoH | F2.3 đến F2.7, M1, M3, M4 |
| 19 | **Lát 4, Windows Service** cộng ProgramData cộng ACL cộng ghim chứng chỉ | F5.3, F5.7, M5 |
| 20 | Bố cục co giãn cho điện thoại | Mục 8 (`/dashboard`) |
| 21 | Migration (Alembic); seed đã làm 17/11 | Mục 8 (`/server`) |

Nếu chỉ còn ít thời gian, thứ tự có lợi nhất: phần còn lại của nhóm 1 (khoảng nửa ngày), rồi **lát 3** (chặn thật), rồi **lát 5** (DNS proxy), vì hai lát này mở khóa phần "trọng tâm đánh giá" của đề. Báo cáo hiện đã viết **đúng với trạng thái thật** và có chỗ đánh dấu để cập nhật khi từng lát xong.

## 9. Cách chạy lại phần kiểm chứng

```bash
cd web    && npm test                                   # 166 test
cd server && .venv/Scripts/python.exe -m pytest         # 94 test
cd agent  && .venv/Scripts/python.exe -m pytest         # 189 test
```

Thử web ở chế độ mô phỏng: `npm run dev` rồi mở `http://127.0.0.1:5173`, đăng nhập `an.me` / `matkhau123`. Dùng `127.0.0.1` thay `localhost` nếu trình duyệt báo `ERR_NETWORK_IO_SUSPENDED`.
