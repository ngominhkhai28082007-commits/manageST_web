# AI_USAGE: khai báo sử dụng công cụ AI

> Soạn ngày 2026-11-17, cập nhật 2026-12-28. **Nhóm đã đọc và duyệt ngày 27/11/2026**, kể cả các chỗ trước đó đánh dấu "nhóm xác nhận" (thông tin không kiểm chứng được từ kho mã). **Phần sửa ngày 28/12/2026 (số commit, mô hình Opus 5.6 và nhật ký ở mục 7) chưa được nhóm duyệt.** Còn các ô nhóm phải tự điền: dòng "Phần không dùng AI" (mục 3) và bảng xác nhận (mục 6).
> Số liệu lấy từ lịch sử git của kho, tính ngày 2026-12-28 trên `main` tại commit `99b3379`: nhánh `main` có **79 commit** (từ Pull Request #1 trở đi, hầu hết được Squash and Merge thành một commit), **78 commit** có dòng `Co-Authored-By: Claude` (Claude Sonnet 5.5, Claude Opus 5.5 và Claude Opus 5.6); commit còn lại là commit gộp nhánh (#11). Tính cả các nhánh trong kho thì có 173 commit từ 2026-10-23 đến 2026-12-28, trong đó 170 commit có dòng đồng tác giả.
> Đề yêu cầu nêu rõ: **phần nào, công cụ nào, đã kiểm chứng ra sao**.

## 1. Tóm tắt

Nhóm dùng AI **ở mức cao**: AI (chủ yếu Claude Code) viết phần lớn mã nguồn, test và tài liệu theo yêu cầu của nhóm. Để người học vẫn làm chủ sản phẩm, nhóm đặt quy tắc làm việc ngay trong kho (`CLAUDE.md`), trong đó quan trọng nhất là **Quy định 4 (minh bạch và đồng thuận)**: AI phải từ chối xây tính năng theo dõi lén. Từ 17/11 đến 21/11/2026 còn có quy tắc **hỏi-đáp trước mọi thay đổi mã** (AI giải thích cơ chế, hỏi 3 đến 5 câu kiểm tra, chờ người học nói "ổn" mới sửa mã); ngày 21/11/2026 nhóm bỏ quy tắc này và quy tắc Git khỏi `CLAUDE.md`, nay AI chỉ tóm tắt đã đổi gì sau khi làm. Mọi khẳng định trong báo cáo được đối chiếu với mã và với lần chạy test thật.

## 2. Công cụ đã dùng

| Công cụ | Dùng ở đâu | Nguồn thông tin |
|---|---|---|
| **Claude Code** (Anthropic), mô hình Claude Sonnet 5.5, Claude Opus 5.5 và Claude Opus 5.6 (từ 27/12/2026) | Viết mã `web/`, `server/`, `agent/`; viết test; sửa lỗi; viết tài liệu; chạy test và thử giao diện | Dòng `Co-Authored-By` trong 78 trên 79 commit của `main` |
| Các skill của Claude Code: `ui-ux-pro-max` (bảng màu, font, khoảng cách), `emil-design-eng` (chuyển động, tương tác) | Chọn nền thiết kế và rà soát độ hoàn thiện giao diện | Quy định 2 trong `CLAUDE.md` |
| Quy trình lập kế hoạch của Claude Code (brainstorming, writing-plans) | Thiết kế và kế hoạch giao diện | kế hoạch tạm đã xóa khỏi kho sau khi làm xong, còn trong lịch sử git (thư mục `docs/superpowers/`) |
| **Claude** trên giao diện thiết kế (canvas) | Bộ wireframe (36 màn trong kho, nay lưu ở `wireframe/`) | Ghi chú dự án (nhóm đã xác nhận) |
| **ChatGPT** (OpenAI) | Tạo ảnh tham chiếu cho logo (`design/logo/tham-chieu.png`); Claude Code dựng lại thành SVG | Ghi chú dự án (nhóm đã xác nhận) |
| Claude (đợt rà soát nộp bài, 2026-11-16 và 2026-11-17) | Đối chiếu đề với sản phẩm, soạn nháp báo cáo, bộ dữ liệu kiểm thử, hỏi-đáp vấn đáp, kịch bản video; chạy test và đo thật | Các file trong `docs/ra-soat/`, `docs/BaoCao.docx`, `docs/BaoCaoKyThuatMang.pdf` |

Nhóm **không** dùng AI để: nộp bài thay, tạo số liệu đo, hay tạo ảnh chụp kết quả giả. Số đo và ảnh chụp trong báo cáo đến từ lần chạy thật; chỗ chưa đo được ghi rõ là "chưa đo".

## 3. Phần nào do ai làm, kiểm chứng ra sao

| Phần | AI làm gì | Nhóm làm gì | Cách kiểm chứng |
|---|---|---|---|
| **Web** `web/` (React, Vite, TypeScript, Tailwind) | Viết mã giao diện, kho dữ liệu giả và kho nối máy chủ, 229 test | Đặt yêu cầu, chọn phong cách tối giản, duyệt từng màn, quyết định (ví dụ chỉ làm bản máy tính, ngày 23/10/2026) | 229 test, `oxlint`, `tsc` qua `npm run build`; thử từng màn trên trình duyệt ở cả hai chế độ chạy |
| **Máy chủ** `server/` (FastAPI, SQLAlchemy, SQLite) | Viết API, bảo mật (phiên cookie, CSRF, TOTP có mã QR và mã dự phòng, AES-GCM, CSP), migration Alembic, 227 test | Quy định về đồng thuận, thời hạn lưu 90 ngày, nút xóa dữ liệu; duyệt | 227 test; chạy thật với web (hai tab, WebSocket); kịch bản e2e với agent |
| **Agent** `agent/` (Python, đủ 5 lát) | Viết ghép nối, đếm giờ, đồng bộ, chuông WebSocket, cổng nội bộ, Tray UI, chặn thật, dịch vụ Windows, DNS proxy, proxy HTTP; 438 test | Quyết định làm agent thật; trả lời hỏi-đáp trước từng lát | 438 test, trong đó 25 kịch bản e2e chạy agent thật với server thật; chạy thật bằng dòng lệnh trên Windows |
| **Tài liệu** (`README.md`, `Architecture.md`, `docs/bao-cao-web.md`, `workflow.md`, `PRIVACY.md`, `THREATMODEL.md`) | Soạn nháp từ mã | Đọc, sửa, xác nhận (nhóm đã duyệt 27/11/2026) | Mỗi khẳng định chỉ vào file và tên hàm hoặc tên test; số test lấy từ lần chạy thật; chỗ chưa làm ghi rõ |
| **Báo cáo** (`BaoCao.docx`, `BaoCaoKyThuatMang.pdf`) | Soạn nháp theo mẫu của Khoa, dựa trên mã, test và số đo thật | Điền tên, phân công, phần trăm đóng góp; đọc và sửa; **chụp Wireshark (đã chụp 26/11/2026) và quay video** | Bảng đối chiếu `docs/ra-soat/01-doi-chieu-yeu-cau.md`; đánh dấu rõ thiết kế và số đo |
| **Chương trình đo và số liệu thô** (báo cáo kỹ thuật mạng) | Viết chương trình đo (nguyên mẫu DNS proxy, bộ đo CPU và RAM, bộ chuyển tiếp TCP nuốt gói, bộ thử đường vòng và đồng hồ), chạy trên máy thử và ghi số liệu thô | Đọc hiểu cách đo, chụp Wireshark, chạy lại để đối chiếu | Số trong báo cáo lấy trực tiếp từ các tệp JSON ở `docs/ky-thuat-mang/du-lieu-do/`; các chương trình đo của đợt 17/11/2026 chưa nằm trong kho, còn các công cụ đo về sau đã vào kho (`agent/tools/do_sai_so_gio.py`, `docs/ky-thuat-mang/do-m3-safemode.ps1`, `do-m5.ps1`); mỗi phép đo nêu phương pháp và giới hạn; phần chưa đo ghi rõ |
| **Wireframe và logo** | Vẽ SVG theo mô tả; dựng lại logo từ ảnh nhóm chọn | Chọn hướng thiết kế và logo cuối cùng | Nhóm duyệt bằng mắt; logo so với ảnh tham chiếu |
| **Phần không dùng AI** | | **[nhóm điền]**: ví dụ đọc đề, thử trên máy Windows thật, quay video, thuyết trình | |

## 4. Quy trình kiểm soát (từ `CLAUDE.md`)

1. **Hỏi-đáp trước khi sửa mã (Quy định 3, áp dụng 17/11 đến 21/11/2026, nay đã bỏ).** AI giải thích cơ chế bên dưới, hỏi 3 đến 5 câu về *cơ chế và lý do* (không hỏi mẹo cú pháp), chờ trả lời, giải thích lại nếu sai, và chỉ làm khi chính người học nói "ổn". Từ 21/11/2026 không còn bước hỏi kiểm tra trước khi làm; AI vẫn tóm tắt đã đổi gì, ở file nào, chạy thế nào. Phần mã viết sau ngày này vì vậy phụ thuộc vào việc nhóm tự đọc lại và vấn đáp (`docs/ra-soat/05-van-dap.md`).
2. **Minh bạch và đồng thuận (Quy định 4).** AI phải từ chối xây tính năng theo dõi lén, giải thích lý do và đề xuất phương án minh bạch.
3. **Quy trình Git (Quy định 5 đến 21/11/2026; sau đó vẫn làm theo thói quen).** Mỗi tính năng một nhánh `feature/...` từ `main`; commit nhỏ theo `<loại>: <mô tả>`; AI chỉ commit hay đẩy khi nhóm yêu cầu; nhóm **tự đọc lại diff trên GitHub** rồi mới Squash and Merge (một số Pull Request do AI thực hiện thao tác gộp khi nhóm yêu cầu, xem mục 7); không commit file bí mật.
4. **Dấu vết.** Mỗi commit do AI tham gia mang dòng `Co-Authored-By`.
5. **Riêng tư.** Không đưa mật khẩu, khóa hay thông tin cá nhân vào lời nhắc gửi cho dịch vụ bên ngoài.

## 5. Rủi ro của việc dùng AI và cách giảm

| Rủi ro | Cách nhóm giảm |
|---|---|
| AI viết sai hoặc bịa chi tiết | Test tự động (894 test, 27/12/2026), chạy thật trên trình duyệt và Windows, đối chiếu mỗi khẳng định tài liệu với mã. Tài liệu ghi rõ phần nào là thiết kế, phần nào đã đo |
| Mã có lỗ hổng bảo mật | `docs/THREATMODEL.md` (STRIDE) và checklist ASVS; nêu thẳng các chỗ chưa đạt yêu cầu của đề (mật khẩu 10 ký tự trong khi ASVS đòi 12, chưa quét thư viện tự động...) |
| Người học không hiểu mã mình nộp | Hỏi-đáp trước khi sửa mã (17/11 đến 21/11/2026, nay đã bỏ); `docs/ra-soat/05-van-dap.md` gồm câu hỏi và đáp án cho buổi vấn đáp cá nhân |
| Giấy phép và bản quyền | Dùng thư viện mã nguồn mở phổ biến (FastAPI, SQLAlchemy, React, Vite, httpx, pystray, Pillow) qua trình quản lý gói; không sao chép mã từ nguồn khác (nhóm đã xác nhận) |
| Báo cáo nói quá sản phẩm | Báo cáo viết theo trạng thái thật: agent đã có đủ 5 lát (chặn thật, dịch vụ Windows, DNS proxy); chỗ chưa kiểm thật (khởi động từ USB, gỡ dịch vụ; VPN và Safe Mode chỉ thử trên tài khoản quản trị) ghi rõ trong báo cáo kỹ thuật mạng |

## 6. Xác nhận của nhóm

Mỗi thành viên xác nhận đã đọc tài liệu này và **giải thích được** phần mình phụ trách khi vấn đáp.

| Họ và tên | MSSV | Phần phụ trách | Đã đọc và hiểu | Ngày |
|---|---|---|---|---|
| **[Thành viên 1]** | **[MSSV]** | **[điền]** | **[ ]** | **[ ]** |
| **[Thành viên 2]** | **[MSSV]** | **[điền]** | **[ ]** | **[ ]** |
| **[Thành viên 3]** | **[MSSV]** | **[điền]** | **[ ]** | **[ ]** |

## 7. Nhật ký sử dụng AI theo ngày

> **Nguồn:** lịch sử các phiên Claude Code lưu trên máy phát triển (yêu cầu của nhóm, ngày giờ, mô hình) và lịch sử git. Yêu cầu được **tóm tắt**, không chép nguyên văn; thông tin cá nhân đã bỏ. Ngày tính theo giờ UTC của phiên, nên việc làm rạng sáng có thể ghi vào hôm trước.
> **Không có trong nhật ký:** phần nhóm dùng Claude trên giao diện thiết kế, ChatGPT (chỉ biết lần tạo ảnh logo ngày 06/11) và AI trên máy khác. Nhóm bổ sung ở dòng cuối bảng nếu có.
> **Mô hình:** S = Claude Sonnet 5.5, O = Claude Opus 5.5, O6 = Claude Opus 5.6.

| Ngày (2026) | Mô hình | Nhóm yêu cầu AI | AI làm ra | Dấu vết kiểm chứng |
|---|---|---|---|---|
| 19/10 | S | Soạn quy định làm việc giữa AI và người dùng; ghi lại kiến trúc | Bản đầu của `CLAUDE.md`, `Architecture.md` | commit `3bd9886`, `aa5add3` |
| 22/10 | S | Chia việc thành wireframe, UI/UX, backend; vẽ wireframe, bắt đầu từ thêm thiết bị và đồng thuận | Danh sách việc, các wireframe đầu tiên | Nhóm xem từng màn rồi mới cho làm tiếp |
| 23/10 | S, O | Gom điều khoản vào một màn Chính sách; cho trẻ tự gỡ app; đơn giản hóa lịch tuần; đưa kho lên GitHub | Wireframe phía phụ huynh, phía trẻ và chính sách | 8 commit đầu của kho; ba quyết định thiết kế là của nhóm |
| 24/10 | S, O | Đối chiếu wireframe với mẫu tham khảo, lấy 8 điểm hay; vẽ màn đăng ký, đăng nhập | Bổ sung 7 nhóm màn; lệnh có ba nấc trạng thái | AI hỏi, nhóm trả lời trước khi sửa; PR #1 |
| 02/11 | S | So sản phẩm với đề, sửa theo đề | Hạn lưu 90 ngày, luồng xóa toàn bộ dữ liệu | PR #2, #3 |
| 03/11 | S | Thiết kế giao diện theo wireframe, màu tươi sáng, biểu đồ sinh động | Thiết kế các màn, khung web React | Nhóm xem và góp ý trên canvas thiết kế |
| 04/11 | S | Làm lần lượt các bước còn lại; viết báo cáo về web | Đủ màn web, máy chủ FastAPI, nối web với máy chủ, `docs/bao-cao-web.md` | Test máy chủ đầu tiên (`6b1c790`) |
| 06/11 | S (và ChatGPT cho ảnh logo) | Đổi biểu đồ sang ống và vòng, đồng bộ các màn; soạn mô tả để tạo logo | 14 commit giao diện, logo Giờ Xanh dạng SVG | Nhóm chọn logo và duyệt từng biểu đồ |
| 07/11 | S | Làm nốt để có sản phẩm chạy được; làm agent thật | PR #4 đến #7; agent lát 1 (ghép nối, đếm giờ, chính sách, chuông) | Test e2e agent thật với máy chủ thật (`dc1196d`) |
| 10/11 | S | Tóm tắt luồng hoạt động; gộp PR #8 và #9 | Tray UI, `workflow.md` | Test e2e cho Tray; AI thực hiện thao tác gộp theo yêu cầu |
| 16/11 | S | Đọc lại đề, tìm phần điểm cộng và yêu cầu tối thiểu còn thiếu | `docs/ra-soat/`, nháp báo cáo, chạy thử web theo 64 mục | Mỗi kết luận chỉ vào tệp, hàm hoặc test |
| 17/11 | S | Hỏi-đáp trước khi sửa; sửa các chỗ lệch đề bắt buộc | Mật khẩu 10 ký tự, khóa 5 lần sai, khớp tên miền con, nhật ký có IP và giá trị cũ, mới | Bộ dữ liệu 90 tên miền: trước sửa chặn đúng 30/50, sau sửa 50/50 |
| 21/11 | S | Liệt kê việc còn thiếu theo đề, làm cả phần khuyến khích | Chặn thật, dịch vụ Windows, DNS proxy, HMAC, DPAPI, ghim chứng chỉ | 30 commit nhỏ kèm test |
| 22/11 | S | Rà từng nhóm F1 đến F5, M1 đến M6; đổi chu kỳ lấy mẫu thành 5 giây | Năm mục điểm cộng, lưới lịch 7×48, sự kiện `app_start` | `docs/ra-soat/01-doi-chieu-yeu-cau.md` |
| 23/11 | S | Hướng dẫn cài dịch vụ, chẩn đoán lỗi từ kết quả nhóm dán vào | Sửa lỗi tường lửa khi cài, lỗi DNS proxy mất socket | Nhóm tự cài và chạy lệnh trên máy thật; `ket-qua-chan-dns.md` |
| 24/11 | S, O | Sửa lỗi còn lại; đẩy lên GitHub và gộp | Giữ socket DNS, trỏ lại DNS khi đổi mạng (#11) | Có test kèm bản sửa (`4fbbc1f`) |
| 26/11 | O | Hướng dẫn bắt gói bằng Wireshark; chèn ảnh vào báo cáo | PR #12, #13; đo sai số đếm giờ +0,2 giây trong một giờ | Nhóm tự bắt gói và chụp ảnh |
| 27/11 | S, O | Làm nốt phần mã tùy chọn; ghi kết quả thử VPN; dựng bản nộp | PR #14 đến #16; mã QR, mã dự phòng, xóa tài khoản, CSP, Alembic | Nhóm tự thử VPN; 840 test không lỗi |
| 28/11 | O | Tìm báo cáo, mở PR, gợi ý phân công quay video | PR #17 | Nhật ký test 27/11 trong kho |
| 29/11 | O | Rà lỗi, thử rồi sửa hai đến ba vòng | PR #18: quota dùng chung giữa các máy, sửa lỗi từ lần rà soát | Test kèm bản sửa (`ef37b9f`) |
| 30/11 | O, S | Dựng hai máy, để AI điều khiển máy B qua SSH và đo số liệu | PR #19, #20; kết quả T3 đến T11 | `docs/ra-soat/06-kiem-thu-hai-may.md`; nhóm thao tác trên máy của trẻ |
| 27/12 | O6 | Kiểm lại theo đề; sửa lỗi đăng nhập Google giả lập; làm F4.5 | PR #21; cập nhật tài liệu | 894 test không lỗi |
| 28/12 | O6 | Dựng lại bản nộp; cập nhật báo cáo, thêm use case, viết nhật ký này và kịch bản video | `docs/BaoCao.docx`, mục 7, `docs/ra-soat/07-kich-ban-youtube.md` | Chạy lại 894 test; bản sửa đang chờ nhóm đọc |
| **[nhóm điền]** | | **[việc dùng AI ngoài các phiên trên, nếu có]** | | |

**Ba lần AI sai và cách phát hiện:**

1. Bộ lọc tên miền trên web ban đầu chỉ so khớp chính xác, nên `www.facebook.com` lọt khi chặn `facebook.com`. Bộ dữ liệu 90 tên miền phát hiện, sửa ngày 17/11.
2. DNS proxy qua hết test nhưng mất socket trên máy thật, làm máy mất toàn bộ DNS. Nhóm chạy thật ngày 23/11 mới lộ ra, sửa ngày 23 và 24/11.
3. Đăng nhập Google giả lập vẫn mở khi chạy ngoài chế độ phát triển. Lần rà soát ngày 27/12 phát hiện, nay máy chủ trả 403.
