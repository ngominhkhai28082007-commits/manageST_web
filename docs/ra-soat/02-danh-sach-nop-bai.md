# Danh sách nộp bài: có gì, thiếu gì

> Rà soát ngày 2026-11-17, đối chiếu **mục 8 "Sản phẩm phải nộp"** của đề `DoAn01.docx` với kho `manageST_web` (nhánh `feature/agent-tray-ui`, commit `ef746b8`).
> Mọi tệp mới trong đợt này **chưa commit** (Quy định 5: chỉ commit khi nhóm yêu cầu). Xem mục 5 để biết cách đưa vào Git.
> **Cập nhật 2026-12-27:** số test hiện tại (chạy lại ngày 27/12) là web 229, server 227, agent 438, tổng 894 (25 kịch bản e2e), tất cả đạt. Thư mục nộp dựng ngày 27/11 cũ hơn mã hiện tại, phải dựng lại trước khi nộp. Các ảnh chụp, bảng đo cài thử và các chỗ ghi 840 ở bên dưới là của bản ngày 27/11; muốn khớp 894 thì phải chụp và đo lại. Bảng đo cài thử ở mục 1 giữ số của commit `ef746b8`.
> **Cập nhật 2026-11-27 tối:** đã có 3 ảnh chụp test và nhật ký mới (`docs/ket-qua-test/`), script dựng thư mục nộp `docs/ra-soat/dung-thu-muc-nop.ps1` (mục 6), và đã cài thử từ bản nộp: **khoảng 3 phút, cả 840 test đạt** (mục 1, lưu ý README). **Chỉ còn việc của người:** video, điền tên, MSSV, giảng viên, phần trăm đóng góp, email liên hệ (bảng ở mục 5).

## 1. Bảng theo mục 8 của đề

Tình trạng: **Đạt**, **Có nháp** (đã soạn, nhóm phải đọc và xác nhận), **Một phần**, **Chưa**.

| # | Tệp hoặc thư mục theo đề | Đề yêu cầu | Hiện có trong kho | Tình trạng | Việc cần làm |
|---|---|---|---|---|---|
| 1 | `/agent` | Mã nguồn, `requirements.txt`, hướng dẫn cài dịch vụ; chạy được trên máy Windows sạch | `agent/` có mã, README, `pyproject.toml`, `requirements.txt`, 438 test. **Có dịch vụ Windows từ 21/11/2026** (`setup-folder`, `install-service --enforce`, `uninstall-service`; hướng dẫn trong `agent/README.md`), **đã cài và thử trên máy thật từ 23/11/2026** (tài khoản trẻ là người dùng tiêu chuẩn; kết quả ở `docs/ky-thuat-mang/ket-qua-chan-dns.md`); chạy thử không cần quyền bằng `pair`, `run`, `tray` | Một phần | Chưa thử trên một máy Windows chưa từng cài gì (mới thử trên bản nộp giải nén ra thư mục mới, cùng máy); chưa thử `uninstall-service` trên máy thật |
| 2 | `/server` | FastAPI, **migration**, **dữ liệu mẫu (seed)**; tài khoản demo trong README | `server/` có mã, README, 227 test. **Có migration Alembic từ 27/11/2026** (`alembic.ini`, `ogk_server/migrations/`; máy chủ tự nâng cấp lúc khởi động, cơ sở dữ liệu cũ được vá và đánh dấu một lần; test kiểm migration không lệch khỏi model). **Có seed** (`python -m ogk_server.seed`, chỉ chạy khi bật `OGK_DEV_MODE`; thêm 17/11/2026), tạo tài khoản `an.me` / `matkhau123`; README đã hướng dẫn | Đạt | Không còn việc |
| 3 | `/dashboard` | Giao diện phụ huynh và màn hình minh bạch cho trẻ; **dùng được trên trình duyệt điện thoại** | `web/` (tên khác; README ghi "`web/` chính là `/dashboard` của đề" từ 27/11/2026). Có đủ dashboard và Màn hình minh bạch. **Dùng được trên điện thoại từ 22/11/2026**: đã đo trên trình duyệt, cả 8 màn phụ huynh không tràn ngang ở 390, 768 và 1440 px | Đạt | Không còn việc |
| 4 | `/tests` | Tối thiểu 15 unit test và 5 kịch bản tích hợp; **nộp kèm ảnh chụp kết quả chạy** | **894 test** (27/12/2026: web 229, server 227, agent 438; 25 e2e). **3 ảnh chụp cửa sổ chạy test thật** và nhật ký đầy đủ ở `docs/ket-qua-test/` (của ngày 27/11/2026, commit `7654161`, lúc đó 840 test), kèm `README.md` chỉ đường tới test của từng phần; trong bản nộp là thư mục `tests/` | Đạt | Không còn việc |
| 5 | `/docs/BaoCao.docx` | Báo cáo chính 20–30 trang; mục phân công và tự đánh giá đóng góp theo phần trăm | **Có nháp** theo mẫu trình bày của Khoa CNTT, **30 trang** (bìa, 4 trang phần đầu, 25 trang nội dung kèm phụ lục; các chương nối tiếp nhau để không vượt 30 trang). Bìa có chỗ trống cho logo trường, tên, MSSV | Có nháp | Điền tên, MSSV, giảng viên, phân công và phần trăm (tổng 100%); đọc và sửa; cập nhật mục lục (Word: chọn tất cả, bấm F9); kiểm tra số trang |
| 6 | `/docs/BaoCaoKyThuatMang.pdf` | Phụ lục M1 đến M6; hạng mục trọng tâm | **Có bản nháp với số đo thật** (17/11/2026): CPU và RAM của agent, độ trễ áp dụng chính sách, độ trễ DNS trên nguyên mẫu, 3 kịch bản chịu lỗi, thử nghiệm đường vòng, đồng hồ; mỗi mục ghi rõ thiết kế, nguyên mẫu hay đo thật. Số liệu thô ở `docs/ky-thuat-mang/du-lieu-do/`; bản Word để sửa ở `docs/ky-thuat-mang/BaoCaoKyThuatMang.docx` | Có nháp | Ảnh Wireshark đã chèn vào M1.3 (26/11, Hình 2 đến Hình 5); điền tên và MSSV ở bìa; đo lại M3 (mục 1 đến 5) và M4.2 khi có DNS proxy; thử khởi động từ USB (VPN và Safe Mode đã thử 27/11); đọc hiểu chương trình đo trước khi đưa vào kho (Quy định 3); xuất lại PDF sau khi sửa |
| 7 | `/docs/PRIVACY.md` | Bảng dữ liệu, mục đích, thời hạn, người xem; thêm bản cho trẻ đọc | **Đã duyệt 27/11/2026** (`docs/PRIVACY.md`, có bản cho trẻ ở mục 7; khớp Chính sách bản 1.2) | Đạt | Điền email liên hệ ở cuối mục 7 |
| 8 | `/docs/THREATMODEL.md` | Bảng STRIDE và checklist ASVS; tối thiểu 8 mối đe dọa | **Đã duyệt 27/11/2026**: 19 mối đe dọa, có hai kịch bản bắt buộc | Đạt | Không còn việc |
| 9 | `/docs/AI_USAGE.md` | Khai báo sử dụng AI: phần nào, công cụ nào, kiểm chứng ra sao | **Đã duyệt 27/11/2026** (đã sửa các chỗ lỗi thời: số commit, Quy định 3 và 5 đã bỏ, trạng thái agent) | Có nháp (chờ điền) | Điền dòng "Phần không dùng AI" và bảng xác nhận cuối (tên, MSSV, phần phụ trách) |
| 10 | `/demo/video.mp4` | Video 5–7 phút, có phụ đề hoặc thuyết minh tiếng Việt | **Chưa có** (nhóm tự làm) | Chưa | Quay theo kịch bản `04-kich-ban-video.md`; đặt ở `demo/video.mp4` (thư mục này Git bỏ qua vì video nặng; script dựng bản nộp tự chép vào) |
| 11 | `/README.md` | Cài đặt được trong 15 phút trên máy sạch; giảng viên cài thử theo tài liệu | `README.md` có hai cách chạy và kịch bản 5 phút. **Đã chạy thử từ bản xuất sạch của kho: khoảng 70 giây** (cache đã ấm, cần có Node, Python 3.12 và `uv`) | Đạt (có lưu ý) | Xem lưu ý dưới bảng |

**Lưu ý về README (mục 11):**

- Số test agent trong README chỉ đúng khi đã chạy thêm `uv pip install -e ../server`: không cài thì cụm e2e (cần máy chủ) bị bỏ qua. Nên giữ bước cài `../server` trong hướng dẫn agent.
- README nên ghi rõ **yêu cầu cài trước**: Node.js 20.19 trở lên hoặc 22.12 trở lên, Python 3.12 trở lên, `uv` (hoặc `pip`).
- "Máy sạch" của thầy có thể chưa có Python hay Node: nên thêm một đoạn "cài từ đầu" (liên kết tải và phiên bản) và đo lại thời gian trên một máy thật sự mới.

Kết quả đo lần cài thử (2026-11-16, commit `ef746b8`, máy phát triển, cache npm và `uv` đã ấm; số test trong bảng là của commit đó, nay web là 166 và server là 87):

| Bước | Thời gian | Kết quả |
|---|---|---|
| Xuất bản sạch của kho (`git archive`) và giải nén | 6,5 giây | Xong |
| Web: `npm install` | 10,7 giây | 65 gói |
| Web: `npm test`, `npm run lint`, `npm run build` | 1,7; 0,6; 2,5 giây | 159 test đạt; lint sạch; build xong |
| Server: tạo venv và cài (`uv`) | 0,4 và 6,3 giây | Xong |
| Server: `pytest` | 22,4 giây | 76 test đạt |
| Agent: tạo venv và cài (`uv`) | 0,0 và 3,7 giây | Xong |
| Agent: `pytest` (chưa cài `../server`) | 15,6 giây | 177 đạt, 1 bị bỏ qua |
| **Tổng** | **khoảng 70 giây** | Cài lạnh (chưa có cache) sẽ lâu hơn, ước vài phút |

## 2. Các thứ thầy có thể hỏi mà kho chưa có

Ngoài mục 8, nhiều chỗ của đề kéo theo giấy tờ nộp kèm:

| Tài liệu | Nguồn trong đề | Tình trạng |
|---|---|---|
| Bảng phân loại tên miền tối thiểu 200 mục | F2 BẮT BUỘC: "nộp kèm" | **Có nháp** 211 mục: `docs/du-lieu-kiem-thu/phan-loai-ten-mien.csv` |
| Bộ 50 tên miền kiểm thử (an toàn, công khai) | F2 và Phụ lục | **Có nháp** 90 truy vấn: `docs/du-lieu-kiem-thu/ten-mien-kiem-thu.csv` |
| Đặc tả vòng đời và giao thức (ghép đôi, heartbeat, WebSocket, ngoại tuyến, chính sách hết hạn) | Mục 4.3: "bắt buộc đặc tả trong báo cáo" | Có nháp trong `BaoCao.docx`, chương 3. **Chưa quyết** fail-open hay fail-closed (P5) |
| Quyết định thiết kế và lý do (khi lệch đề) | Vấn đáp | `docs/ra-soat/01-doi-chieu-yeu-cau.md`, mục 7 |
| Câu hỏi và đáp án cho vấn đáp cá nhân | Hình thức chấm: sản phẩm, báo cáo và **vấn đáp cá nhân** | `docs/ra-soat/05-van-dap.md` |

## 3. Ảnh chụp kết quả chạy test

**Đã chụp 27/11/2026** (nhánh `docs/hoan-tat-nop-bai`, commit `7654161`): `docs/ket-qua-test/anh/anh-chup-web.png` (220 đạt), `anh-chup-server.png` (207 đạt), `anh-chup-agent.png` (413 đạt, có 22 e2e). Mỗi ảnh là cửa sổ PowerShell chạy lệnh test thật, dòng cuối ghi giờ chạy, nhánh và commit. Nhật ký đầy đủ cùng lần chạy: `web.txt`, `server.txt`, `agent.txt`.

Chụp lại khi mã đổi:

```powershell
cd web;    npm test
cd server; .venv\Scripts\python.exe -m pytest
cd agent;  .venv\Scripts\python.exe -m pytest   # cần đã cài ..\server để chạy 22 e2e
```

## 4. Mẫu trình bày báo cáo (Khoa CNTT, ĐH KHTN)

Mình dựa vào **hai văn bản chính thức của Khoa CNTT** tìm được trên trang của Khoa: "Hướng dẫn viết báo cáo thực tập" và "Một số qui định về hình thức trình bày khóa luận tốt nghiệp". Không tìm được mẫu riêng cho **đồ án môn học**, nên cần hỏi thầy xem môn có mẫu riêng không.

| Mục | Quy định của Khoa | Đã áp dụng trong `BaoCao.docx` |
|---|---|---|
| Khổ giấy, in | A4, một mặt | A4 |
| Font | Times New Roman, cỡ 13 (khóa luận cho phép 13 hoặc 14), Unicode | Times New Roman 13 |
| Giãn dòng | 1,5 lines | 1,5 |
| Lề | Báo cáo thực tập: trên 3,5; dưới 3; trái 3,5; phải 2 cm. **Khóa luận: trên 3; dưới 3,5; trái 3,5; phải 2 cm** | Theo khóa luận: trên 3; dưới 3,5; trái 3,5; phải 2 cm |
| Số trang | Giữa, cuối trang | Giữa, cuối trang |
| Đánh số | Chương, mục, tiểu mục bằng số Ả-rập, tối đa ba cấp ("Chương 3", "3.1", "3.1.1"); đánh số bảng và hình | Đã áp dụng |
| Cấu trúc | Bìa, phụ bìa, lời cảm ơn, mục lục, bảng hình và chữ viết tắt, tóm tắt, nội dung (Mở đầu, Tổng quan, Cơ sở lý thuyết, Kết quả, Kết luận, Hướng phát triển), tài liệu tham khảo, phụ lục | Đã áp dụng; thêm lời cam đoan (có trong hướng dẫn báo cáo thực tập) |
| Tài liệu tham khảo | Tác giả, tên bài hoặc sách, nơi xuất bản, năm, trang | Đã áp dụng |

**Hai văn bản của Khoa lệch nhau ở lề trên và dưới** (3 và 3,5 so với 3,5 và 3). Nếu thầy dùng mẫu khác, đổi ở Word: Bố cục, Lề trang. Bìa cứng nền xanh chữ vàng của khóa luận không áp dụng vì nộp bằng tệp. **Chưa chèn logo trường** (không có tệp logo chính thức trong kho): chèn tay nếu thầy yêu cầu.

## 5. Những việc nhóm phải tự làm

| # | Việc | Ai làm được |
|---|---|---|
| 1 | Xin thầy **bản đề đầy đủ** (mục 1, 2, 3, 7: thang điểm, demo D1, nguyên tắc NT1 đến NT4) và hỏi: "bộ 50 tên miền" nghĩa là gì; có mẫu báo cáo riêng không | Nhóm |
| 2 | Điền thông tin trong `BaoCao.docx`: tên và MSSV ba thành viên, lớp, học phần, giảng viên, lời cảm ơn, **mục phân công và phần trăm đóng góp** | Nhóm |
| 3 | ~~Xác nhận `AI_USAGE.md`~~ **Đã duyệt 27/11/2026**; còn điền dòng "Phần không dùng AI" và bảng cuối của `AI_USAGE.md`, và email liên hệ ở `PRIVACY.md` | Nhóm |
| 4 | ~~Chụp ảnh kết quả test~~ **Đã chụp 27/11/2026** (mục 3) | Xong |
| 5 | **Quay video 5–7 phút** theo `04-kich-ban-video.md`, có thuyết minh hoặc phụ đề tiếng Việt | Nhóm |
| 6 | ~~Chụp **Wireshark** thật cho M1~~ **Đã chụp 26/11/2026** (4 ảnh ở `docs/ky-thuat-mang/anh/`), đã chèn vào báo cáo mạng và xuất lại PDF | Xong |
| 7 | Quyết định có làm tiếp lát 3 (chặn thật) và lát 5 (DNS proxy) trước hạn nộp hay không | Nhóm |
| 8 | Dọn kho trước khi nộp: không nộp `.claude/` (`design/logo/phac-thao/` và `.playwright-mcp/` đã xóa 22/11/2026); quyết định có nộp `workflow.md`, `HUONG-DAN-GIT.md` hay không; `CLAUDE.md` liên quan `AI_USAGE.md` | Nhóm |
| 9 | **Lịch sử git chỉ có một tác giả** (97 commit từ cùng một tài khoản). Nếu cả ba người cùng làm, nên nêu đóng góp ngoài mã (thiết kế, kiểm thử, video, báo cáo) ở mục phân công, để thầy không thắc mắc khi hỏi vấn đáp | Nhóm |
| 10 | Đưa vào Git theo Quy định 5: nhánh `feature/...` từ `main`, commit nhỏ `<loại>: <mô tả>`, mở PR, tự đọc diff, Squash and Merge | Nhóm (hoặc nhờ AI khi nhóm yêu cầu rõ) |

## 6. Dựng thư mục nộp đúng cấu trúc của đề

Kho giữ tên `web/` (README và lệnh chạy đều dựa vào tên này; README ghi "`web/` chính là `/dashboard` của đề"). Dựng bản nộp bằng script, **sau khi đã điền và commit mọi thứ**:

```powershell
powershell -ExecutionPolicy Bypass -File docs\ra-soat\dung-thu-muc-nop.ps1 -Video <đường dẫn video.mp4> -Force
```

Script lấy đúng các tệp Git theo dõi ở commit hiện tại (`git archive`, nên không có `.venv`, `node_modules`, cơ sở dữ liệu hay khóa thật; bỏ `.claude/`), thêm `tests/` (ảnh chụp và nhật ký test) và `demo/video.mp4`, ghi ra `D:\Nop\GioXanh` và tệp nén `D:\Nop\GioXanh.zip` (đường dẫn trong tệp nén dùng dấu `/`, giải nén được trên cả macOS và Linux). Cuối cùng script liệt kê những chỗ còn để trống (video, tên, MSSV, giảng viên, email).

**Đã thử 27/11/2026:** giải nén `GioXanh.zip` vào một thư mục mới rồi làm theo README (web: `npm install`, test, lint, build; server và agent: tạo venv bằng `uv`, cài, chạy test). Tổng **khoảng 3 phút** trên máy phát triển (cache npm và `uv` đã ấm), **840 test đạt**, lint sạch, build xong. Cài lạnh trên máy chưa có cache sẽ lâu hơn.

Còn tự làm: mở `BaoCao.docx` bằng Word, cập nhật mục lục (F9) và chuyển thử sang PDF để xem số trang; xuất lại `BaoCaoKyThuatMang.pdf` sau khi điền bìa.
