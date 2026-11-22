# Phân công ba thành viên cho phần còn lại

Mọi việc **AI làm được** trong kế hoạch đã xong (xem `docs/ra-soat/01-doi-chieu-yeu-cau.md`, mục 8). Phần còn lại cần **người**: quyền quản trị trên máy thật, đo bằng đồng hồ, thử vượt rào, duyệt tài liệu và quay video.

| Người | File hướng dẫn | Các mục đề | Cần |
|---|---|---|---|
| **A** | `A-cai-dat-va-mang.md` | F2.6, F2.7, M1 | Máy Windows (nên là máy ảo), quyền quản trị, Wireshark |
| **B** | `B-do-va-vuot-rao.md` | F1.3, M3 | Máy Windows, điện thoại bấm giờ, USB hoặc ISO Linux |
| **C** | `C-tai-lieu-va-video.md` | F3.5, F5.8, mục 8, báo cáo, video | Word, OBS (quay màn hình), micro |

Gán tên: A = ______________ · B = ______________ · C = ______________

## Thứ tự làm

```
Ngày 1   A: dựng môi trường và cài dịch vụ (mục 0 của file A)  ──►  A làm F2.7, F2.6, M1
         B: dựng môi trường, chạy thử công cụ đo 2 phút, bắt đầu đo F1.3 (không cần dịch vụ)
         C: duyệt PRIVACY.md và THREATMODEL.md

Ngày 2   B: làm M3 (sau khi A cài xong dịch vụ), đo F1.3 lần 2 và 3
         C: điền AI_USAGE.md và BaoCao.docx, quay S1 đến S10

Ngày 3   A, B: gửi ảnh và số liệu cho nhóm
         AI: cập nhật tài liệu theo số liệu thật
         C: quay S11, xuất video
         Cả nhóm: họp 30 phút duyệt cuối
```

A và B dùng chung phần dựng môi trường (mục 0 của file A). Nếu có thể, B làm F1.3 trước vì phần đó không cần dịch vụ, rồi mới làm M3 trên máy A đã cài.

## Việc cả ba cùng làm
- Mỗi người đọc `docs/ra-soat/05-van-dap.md`: giảng viên có thể hỏi bất kỳ ai, và mỗi người nên trả lời được các câu về phần mình làm.
- Họp 30 phút ở cuối để thống nhất **phần trăm đóng góp** (tổng 100%).
- Không ai ghi vào tài liệu điều chưa thử thật. Kết quả khác dự kiến vẫn **ghi đúng như thấy**, rồi báo nhóm.

## An toàn khi thử
- Làm trên máy ảo hoặc máy phụ, tạo điểm khôi phục trước.
- Cách thoát khẩn nằm ở cuối file A (`uninstall-service`).
- Quy định 4 không bị phá bất cứ lúc nào: biểu tượng khay luôn hiện, trẻ luôn tự gỡ được app. Nếu trẻ (tài khoản thường) **không** gỡ được app, đó là lỗi cần sửa: báo nhóm ngay.

## Sau khi có kết quả
Gửi ảnh và số liệu cho AI (hoặc báo đường dẫn). AI cập nhật:
- `docs/ra-soat/01-doi-chieu-yeu-cau.md` (chuyển F1.3, F2.6, F2.7, M1, M3 sang "Đạt" nếu đủ bằng chứng),
- `docs/ra-soat/05-van-dap.md`,
- `docs/ky-thuat-mang/BaoCaoKyThuatMang.docx`.

## Công cụ có sẵn
- `agent/tools/do_sai_so_gio.py`: đo sai số đếm giờ (F1.3), ghi vào `docs/ky-thuat-mang/du-lieu-do/f13_sai_so_gio.json`.
- `agent/tools/do_tre_dns.py`: đo độ trễ DNS qua proxy của agent (đã chạy, kết quả ở `m4_dns_agent.json`).
