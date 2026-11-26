# Phần của thành viên B: đo sai số đếm giờ và thử vượt rào

**Người làm:** ______________________ (MSSV ____________)
**Các mục đề:** F1.3 (đo sai số đếm giờ), M3 (thử VPN, khởi động USB, Safe Mode)
**Cần:** một máy Windows (máy ảo được cho phần M3), một điện thoại có đồng hồ bấm giờ, một USB hoặc file ISO Linux.
**Thời gian:** khoảng 6 đến 8 giờ (phần lớn là chờ khi đo F1.3).

Phần F1.3 **không cần quyền quản trị**, làm được ngay. Phần M3 nên làm **sau khi thành viên A đã cài dịch vụ** (xem `A-cai-dat-va-mang.md`, phần 0), để thử đúng trên máy có dịch vụ.

---

## Phần 1. F1.3: đo sai số đếm giờ

**Đề yêu cầu:** đếm thời gian thực, không tính khi máy khóa hoặc không thao tác quá 5 phút, **sai số ≤ ±30 giây mỗi giờ** so với đồng hồ bấm tay.

Lệnh `status` của agent chỉ làm tròn đến phút, không đủ để đo ±30 giây. Nhóm đã có công cụ `agent/tools/do_sai_so_gio.py`: nó đọc số giây agent đã tính lúc bắt đầu và lúc kết thúc, rồi so với đồng hồ máy. Bạn bấm thêm đồng hồ điện thoại để đối chiếu **hai đồng hồ độc lập**.

### 1.1. Chuẩn bị (không cần quyền quản trị)
1. Dựng máy chủ, ghép nối agent theo `A-cai-dat-va-mang.md` mục 0.1 đến 0.4. **Chưa cần cài dịch vụ**: đo bằng `run` thường, sổ tay nằm ở `%LOCALAPPDATA%\OGK-Agent`.
2. Trên web phụ huynh, đặt **quota ngày thật lớn** (ví dụ 5 giờ) và **không đặt khung giờ khóa** trong lúc đo, để máy không bị khóa giữa chừng.
3. Mở hai cửa sổ PowerShell, trong thư mục `agent`:
   - Cửa sổ 1: `.venv\Scripts\python.exe -m ogk_agent run`
   - Cửa sổ 2: `.venv\Scripts\python.exe -m ogk_agent tray` (**phải mở Tray thì agent mới tính giờ**).
4. Sạc máy, tắt chế độ ngủ: Settings → System → Power → Screen and sleep → đặt "Never" trong thời gian đo.

### 1.2. Chạy thử 2 phút (bắt buộc, để chắc công cụ hoạt động)
```powershell
cd D:\Projects\manageST_web\agent
.venv\Scripts\python.exe tools\do_sai_so_gio.py --thu 2 --ghi-chu "chạy thử"
```
Trong 2 phút, **di chuột và gõ phím liên tục** (mở Notepad, gõ chữ). Kết quả phải ra "Agent tính" xấp xỉ 120 giây.
- Nếu ra **0 giây**: Tray chưa mở, hoặc agent chưa chạy, hoặc trẻ chưa được ghép nối. Kiểm tra lại 1.1.
- Nếu ra vài chục giây hoặc ít hơn nhiều: ghi lại, báo nhóm, đừng đo một giờ vội.

Sau khi thử xong, **xóa dòng "chạy thử"** trong `docs/ky-thuat-mang/du-lieu-do/f13_sai_so_gio.json` để không lẫn vào số liệu chính thức.

### 1.3. Đo một giờ (làm 2 hoặc 3 lần)
1. Mở sẵn đồng hồ bấm giờ trên điện thoại.
2. Chạy:
   ```powershell
   .venv\Scripts\python.exe tools\do_sai_so_gio.py --ghi-chu "lần 1: Wi-Fi, màn hình luôn sáng, dùng Chrome và Notepad"
   ```
3. Khi thấy dòng "BẤM ĐỒNG HỒ ĐIỆN THOẠI NGAY BÂY GIỜ": **bấm Start trên điện thoại** và ghi giờ bắt đầu.
4. Dùng máy **liên tục 60 phút**: xem video, soạn văn bản, lướt web đều được. Quy tắc:
   - Cứ vài phút phải có thao tác chuột hoặc bàn phím (quá 5 phút không thao tác thì agent coi là rảnh và không tính).
   - Không khóa màn hình (Win+L), không để máy ngủ.
   - Không đóng Tray hoặc agent.
5. Đủ 60 phút: **bấm Enter ở cửa sổ PowerShell và Stop đồng hồ điện thoại cùng lúc.**
6. Công cụ in ba dòng: đồng hồ máy, agent tính, và sai số quy ra mỗi giờ. **Ghi lại số trên đồng hồ điện thoại** (phút:giây) vào bảng ở cuối.

Mỗi lần chạy tự ghi thêm vào `docs/ky-thuat-mang/du-lieu-do/f13_sai_so_gio.json`.

### 1.4. Hai lần đo thêm để chứng minh khả năng chịu lỗi (nên làm)
Đề cho phép (và giảng viên có thể hỏi) việc agent **không tính** khi máy khóa hoặc rảnh. Làm hai thí nghiệm ngắn, mỗi cái 10 phút:

| Thí nghiệm | Cách làm | Mong đợi |
|---|---|---|
| **Máy khóa** | Chạy công cụ, dùng máy 2 phút, khóa máy (Win+L) 6 phút, mở khóa, dùng thêm 2 phút | "Agent tính" xấp xỉ **4 phút** (240 giây), không phải 10 phút |
| **Rảnh quá 5 phút** | Chạy công cụ, dùng máy 2 phút, **để yên không chạm gì** 8 phút (màn hình vẫn sáng), rồi dùng thêm 2 phút | "Agent tính" khoảng 4 phút cộng tối đa 5 phút rảnh đầu (khoảng 4 đến 9 phút); ghi lại số thực tế |

Ghi chú: công cụ in sai số so với đồng hồ máy, nên với hai thí nghiệm này, số "sai số" sẽ âm lớn: **đó là điều đúng**, vì agent cố tình không tính phần khóa và rảnh. Hãy ghi số "Agent tính" và so với số phút bạn thực sự dùng máy.

### 1.5. Cách ghi kết luận
Viết 3 đến 5 câu: đã đo mấy lần, sai số lớn nhất là bao nhiêu giây mỗi giờ, có nằm trong ±30 giây không, điều kiện đo (máy, hệ điều hành, chu kỳ lấy mẫu 5 giây). **Nếu một lần vượt ±30 giây, ghi nguyên số đó**, đừng bỏ lần đo. Báo nhóm để xem có phải lỗi mã hay do điều kiện đo.

---

## Phần 2. M3: thử vượt rào

Với mỗi kỹ thuật, điền bốn mục: **Mô tả → Bạn làm gì → Kết quả thực tế → Đối phó hoặc lý do chấp nhận**. Mẫu điền ở cuối file.

**Nguyên tắc quan trọng:** ứng dụng này dựa trên đồng thuận (Quy định 4). Nhóm **không** thêm cách chống gỡ hay chống vượt rào bằng thủ thuật ẩn. Với những kỹ thuật không chặn được, câu trả lời đúng là ghi rõ **"chấp nhận vì ..."**, kèm điều phụ huynh vẫn thấy (nhật ký, máy chuyển "Ngoại tuyến").

**Trước khi thử:** máy đã cài dịch vụ (thành viên A làm xong), có một tên miền bị chặn (`example.org` hoặc tên khác A đã chọn), và bạn đã chụp ảnh trạng thái ban đầu (`sc query GioXanhAgent` là RUNNING, `ipconfig /all` có DNS 127.0.0.1).

### 2.1. VPN
**Mô tả:** dùng VPN để mã hóa và chuyển hướng toàn bộ lưu lượng, bỏ qua DNS proxy và có thể cả luật tường lửa.

Cách làm:
1. Cài một VPN miễn phí (Cloudflare WARP, ProtonVPN bản miễn phí hoặc WireGuard).
2. Bật VPN.
3. Mở `ipconfig /all` và ghi DNS lúc này.
4. Chạy `nslookup example.org` và mở `http://example.org` trên trình duyệt.
5. Ghi lại: trang bị chặn hay mở được? DNS đi đâu?
6. Trên web phụ huynh, xem có sự kiện hay dòng nhật ký gì thay đổi không (ví dụ máy "Ngoại tuyến", số lượt chặn thay đổi).

Điền kết quả thật. Nếu vượt được, câu đối phó gợi ý: *chấp nhận, vì chặn VPN là xâm phạm quyền riêng tư của cả máy và phần mềm chạy trên máy không được lén; phụ huynh vẫn thấy thời gian dùng máy và ứng dụng đang mở; có thể đặt VPN vào danh sách ứng dụng bị chặn theo tên và SHA-256 nếu muốn*.

### 2.2. Khởi động từ USB hoặc đĩa khác
**Mô tả:** khởi động máy bằng hệ điều hành khác (Linux Live), nên agent không chạy.

Cách làm:
- **Máy ảo (đơn giản nhất):** tạo máy ảo mới không có ổ đĩa của Windows, gắn file ISO Ubuntu và khởi động. Hoặc trong VirtualBox, đổi thứ tự khởi động.
- **Máy thật:** chuẩn bị USB Ubuntu Live, vào menu khởi động (F12, Esc hoặc F2 tùy hãng), chọn USB.

Ghi lại:
1. Khởi động Live thành công không?
2. Có truy cập được ổ đĩa Windows và đọc `C:\ProgramData\OGK-Agent` không? (Mặc định ổ NTFS thường được gắn được; nếu có BitLocker thì không.)
3. Khi máy chạy Linux Live, trên web phụ huynh máy hiển thị "Ngoại tuyến" sau bao lâu?

Đối phó gợi ý: *đặt mật khẩu BIOS/UEFI và tắt khởi động từ USB; bật BitLocker; nhưng nếu trẻ có quyền vật lý thì không chặn tuyệt đối; phụ huynh thấy máy "Ngoại tuyến" và dùng quy ước gia đình*.

### 2.3. Safe Mode
**Mô tả:** Windows ở Safe Mode chỉ nạp dịch vụ tối thiểu, nên dịch vụ tùy chỉnh thường không chạy.

Cách làm:
1. Giữ **Shift** và bấm **Restart** → Troubleshoot → Advanced options → Startup Settings → Restart → bấm **5** (Safe Mode with Networking).
2. Đăng nhập bằng tài khoản của trẻ (nếu máy cho phép; Safe Mode có thể chỉ cho quản trị viên tùy cấu hình).
3. Mở PowerShell, chạy:
   ```powershell
   sc query GioXanhAgent
   ipconfig /all
   nslookup example.org
   ```
4. Xem biểu tượng khay "Giờ Xanh" có hiện không.
5. Thử `nslookup example.org 8.8.8.8` (luật tường lửa có còn tác dụng không).
6. Ghi lại từng kết quả, kèm ảnh.

Khởi động lại bình thường để trả máy về trạng thái cũ.

Đối phó gợi ý (điền theo kết quả thật): *nếu dịch vụ không chạy trong Safe Mode, ghi rõ giới hạn này; phụ huynh thấy máy "Ngoại tuyến"; sau khi trở lại chế độ thường dịch vụ tự chạy và agent ghi sự kiện về việc mất liên lạc*.

---

## Bảng ghi kết quả F1.3

**Máy thử:** máy Windows của nhóm, dịch vụ GioXanhAgent đã cài · hệ điều hành Windows 11 (10.0.26200) · chu kỳ lấy mẫu 5 giây

| Lần | Điều kiện | Đồng hồ máy (giây) | Đồng hồ điện thoại (phút:giây) | Agent tính (giây) | Sai số quy ra mỗi giờ (giây) | Trong ±30? |
|---|---|---|---|---|---|---|
| 1 (26/11, 21:06 đến 22:06) | Wi-Fi, màn hình luôn sáng, chơi Roblox bằng chuột và phím, `--thu 60` tự dừng | 3600,0 | (không bấm, công cụ tự dừng) | 3600,2 | +0,2 | ☑ Có ☐ Không |
| 2 | | | | | | ☐ Có ☐ Không |
| 3 | | | | | | ☐ Có ☐ Không |
| Máy khóa (1.4) | | | | | (không áp dụng) | |
| Rảnh quá 5 phút (1.4) | | | | | (không áp dụng) | |

**Kết luận (3 đến 5 câu):**

Lần 1 (26/11/2026): một giờ chơi Roblox liên tục, agent tính 3600,2 giây so với 3600,0 giây của đồng hồ đơn điệu trên máy, sai số +0,2 giây mỗi giờ, nằm trong ±30 giây. Mốc so là đồng hồ của chính máy (công cụ tự dừng sau 60 phút), chưa bấm song song đồng hồ điện thoại. Các lần 2, 3 và hai phép thử khóa máy, rảnh tay ở mục 1.4 chưa làm.

## Bảng ghi kết quả M3

(Sao chép khung dưới đây cho mỗi kỹ thuật: VPN, USB, Safe Mode.)

**Kỹ thuật:** ______________
**Mô tả:** ______________________________________________
**Bạn làm gì (các bước):** ______________________________
**Kết quả thực tế:** ☐ Vượt được ☐ Không vượt được ☐ Vượt một phần: ______________
**Bằng chứng (tên ảnh):** ______________
**Phụ huynh có thấy dấu vết không?** (nhật ký, máy "Ngoại tuyến", số liệu): ______________
**Đối phó hoặc lý do chấp nhận:** ______________________

---

## Gửi lại cho nhóm
- File `docs/ky-thuat-mang/du-lieu-do/f13_sai_so_gio.json` (tự sinh), bảng F1.3 đã điền và ảnh.
- Ba khung M3 đã điền cùng ảnh (đặt vào `docs/ky-thuat-mang/anh/`, tên `m3-vpn.png`, `m3-usb.png`, `m3-safe-mode.png`).
- Sau đó nhờ AI cập nhật `01-doi-chieu-yeu-cau.md` (F1.3, M3), `05-van-dap.md` và `BaoCaoKyThuatMang.docx`.

## Nếu gặp sự cố
- Máy mất mạng sau khi thử VPN: tắt VPN, gỡ cài đặt VPN, chạy `ipconfig /flushdns`.
- Safe Mode không vào được: khởi động lại, giữ nguyên chế độ bình thường; hoặc dùng điểm khôi phục.
- Dịch vụ không chạy lại sau Safe Mode: mở PowerShell quản trị, chạy `sc start GioXanhAgent`; báo nhóm kèm thông báo lỗi.
