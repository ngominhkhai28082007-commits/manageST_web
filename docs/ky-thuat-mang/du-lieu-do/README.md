# Số liệu đo thô cho báo cáo kỹ thuật mạng (M1 đến M6)

Ngày đo: **17/11/2026**. Máy: Windows 11 (10.0.26200), 24 lõi logic, Python 3.12.10, không chạy ở chế độ quản trị.
OGK-Server chạy trong tiến trình riêng (uvicorn, cơ sở dữ liệu SQLite tạm); agent nói chuyện với nó qua 127.0.0.1.
Mỗi tệp `.json` giữ **từng mẫu thô** (mảng `raw`) để người chấm kiểm tra lại các con số trong `BaoCaoKyThuatMang.pdf`.

**Từ 30/11/2026 có thêm số đo trên hai máy thật** (7 tệp cuối của bảng): máy A (Windows 11) chạy máy chủ HTTPS và dashboard, máy B (Windows 10) là máy trẻ chạy agent, nối qua Wi-Fi. Cách dựng và bảng kết quả ở `docs/ra-soat/06-kiem-thu-hai-may.md`.

| Tệp | Nội dung | Mục trong báo cáo |
|---|---|---|
| `m1_trace.txt` | Nhật ký gói tin của **nguyên mẫu** DNS proxy: tên bị chặn (NXDOMAIN), tên được phép (chuyển tiếp), một phiên thật với bộ phân giải của mạng làm mốc; kèm tiêu đề DNS và hex từng gói | M1.2 |
| `m3_checks.json` | Thử nghiệm đường vòng bằng một tiến trình thường: hỏi thẳng 1.1.1.1 và 9.9.9.9 qua UDP 53, mở khóa registry DNS để ghi (bị từ chối), DoH tới địa chỉ IP, DoT cổng 853, vào thẳng bằng IP, số tài khoản cục bộ, số dịch vụ khai báo chạy trong Safe Mode | M3 |
| `m4_agent_cpu.json` | CPU và RAM của agent thật, 60 mẫu mỗi giây cho mỗi chế độ (`idle`, `peak`); `raw.cpu` (% của một lõi), `raw.ws_mb` | M4.1 |
| `m4_dns.json` | Độ trễ phân giải DNS: hỏi thẳng bộ phân giải và hỏi qua nguyên mẫu (180 mẫu mỗi đường), tên bị chặn, và chi phí riêng của proxy trên loopback (1.000 mẫu mỗi đường) | M4.2 |
| `m4_dns_agent.json` | **Đo lại 22/11/2026 với DNS proxy thật của agent** (`agent/tools/do_tre_dns.py`, chạy lại được): hỏi thẳng và qua proxy, 40 tên được phép × 6 vòng; tên bị chặn; SafeSearch; từng mẫu thô trong `raw` | M4.2 |
| `m4_policy_latency_chime.json` | Độ trễ áp dụng chính sách khi có chuông WebSocket, 30 lần đổi; `raw` tính bằng giây | M4.3 |
| `m4_policy_latency_heartbeat.json` | Như trên khi **không có chuông** (chỉ heartbeat 60 giây), 30 lần đổi vào thời điểm ngẫu nhiên | M4.3 |
| `m5_A_90.json` | Kịch bản A: mất mạng 90 giây (bộ chuyển tiếp TCP nuốt gói); gồm dòng thời gian các sự kiện nhật ký của agent | M5.1 |
| `m5_B_90.json` | Kịch bản B: máy chủ ngừng 90 giây rồi khởi động lại | M5.2 |
| `m5_C.json` | Kịch bản C: kết thúc tiến trình agent bằng `taskkill /F`, theo dõi trạng thái máy trên dashboard | M5.3 |
| `m6_clock.json` | Nền nhiễu đồng hồ tường so với đồng hồ đơn điệu; độ lệch so với NTP; thử chỉnh đồng hồ với mã agent hiện có; đối chiếu `serverTime` của heartbeat thật | M6 |
| `m4_policy_latency_lan.json` | **Hai máy thật (30/11).** Độ trễ áp dụng chính sách qua Wi-Fi có chuông, 30 lần đổi cách nhau 12 giây: p50 0,49 giây, p95 0,69 giây | M4.3 |
| `p3_lenh_khan_lan.json` | **Hai máy thật (30/11).** Lệnh khẩn qua LAN: khóa, mở khóa, cộng 15 phút, mỗi loại 5 lần, 0,46 đến 0,79 giây | P3 |
| `m5_A_mat_mang_that.json` | **Hai máy thật (30/11).** Tắt card Wi-Fi máy trẻ 602,7 giây: nhịp tim đầu sau 24,7 giây, máy chủ nhận đúng 600 giây, không trùng | M5.1, P4 |
| `m5_hai_may_that.json` | **Hai máy thật (30/11).** Máy chủ tắt 90 giây (nhịp tim đầu 3,5 giây, chuông 32,6 giây) và dịch vụ bị kết thúc (tự chạy lại sau khoảng 5 giây) | M5.2, M5.3 |
| `m6_dong_ho_hai_may.json` | **Hai máy thật (30/11).** Chỉnh đồng hồ Windows thật của máy trẻ: lùi 40 phút, tiến 2 giờ, qua nửa đêm | F1.5, M6 |
| `m1_f2_chan_that_hai_may.json` | **Hai máy thật (30/11).** Chặn thật qua dịch vụ `--enforce`: tên miền NXDOMAIN sau khoảng 1,5 giây, 69/69 tên có thật trong bộ 90 đúng kỳ vọng, ứng dụng bị chặn đóng sau 4,07 giây; ghi rõ phần khóa quota chưa đo | F1.1, F2, M1 |
| `f1_hai_may_chung_quota.json` | **Hai máy thật (30/11).** Hai máy của cùng một trẻ thấy đúng số giây của nhau (180 giây và 3420 giây) | F1 |

## Nói thẳng về giới hạn

- `m4_dns.json` (17/11) là số đo trên **nguyên mẫu**; từ 22/11/2026 agent đã có DNS proxy thật và `m4_dns_agent.json` là số đo lại bằng chính mã của agent.
- Các tệp đo ngày 17/11 và 22/11 làm trên một máy qua loopback, chưa gồm độ trễ mạng thật. Các tệp đo ngày 30/11 (`*_lan.json`, `*_hai_may*.json`, `m5_A_mat_mang_that.json`, `m1_f2_chan_that_hai_may.json`) làm trên hai máy thật qua Wi-Fi; độ trễ trong đó tính theo đồng hồ máy chủ (`applied_at - created_at`), nên là cận trên, và đồng hồ hai máy chỉ đồng bộ tương đối (lệch khoảng 1 giây).
- “Cao điểm” của M4.1 là tải giả lập khắc nghiệt (lấy mẫu gấp 200 lần, heartbeat gấp 60 lần), là cận trên chứ không phải trẻ chơi game nặng.
- Mất mạng ở `m5_A_90.json` (17/11) được **mô phỏng** bằng bộ chuyển tiếp TCP nuốt gói. `m5_A_mat_mang_that.json` (30/11) thì tắt card Wi-Fi thật 10 phút; số phút "thật" lấy từ chính agent, chưa có đồng hồ độc lập, và chưa thử mất mạng nhiều giờ.
- Ở kịch bản A, B, M4.3 agent chạy trong tiến trình đo với cảm biến giả luôn báo “đang dùng”; kịch bản C dùng đúng dòng lệnh `run` của agent (chỉ thay cảm biến); M4.1 dùng agent thật với cảm biến Windows thật.
- Chương trình đo (nguyên mẫu DNS proxy, bộ đo, bộ chuyển tiếp TCP) **chưa nằm trong kho mã**: nhóm đọc và hiểu theo quy trình hỏi-đáp trước khi đưa vào kho.
- Trong lúc đo, máy từng tự ngủ 33 phút (10:09 đến 10:42) làm hỏng một lần chạy; lần đó bị loại và chạy lại. Quan sát này được nêu ở M5.2 vì nó cho thấy trần ba chu kỳ của agent hoạt động thật.
