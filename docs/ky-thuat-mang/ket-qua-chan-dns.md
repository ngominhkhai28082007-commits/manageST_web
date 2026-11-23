# Kết quả kiểm thử chặn tên miền và DNS (F2.3, F2.6, F2.7)

> Đo ngày 23/11/2026 trên máy Windows 11. Phần lớn phép thử chạy ở **tài khoản quản trị** của người thử; riêng các phép thử
> "trẻ có tự đổi được không" (mục F2.7-5) chạy bằng tài khoản `phuc` (người dùng tiêu chuẩn, `whoami` ra
> `desktop-eusu2se\phuc`). Chỗ nào chưa kiểm chứng bằng thực nghiệm đều được đánh dấu.

## Cơ chế

Dịch vụ của agent chạy dưới tài khoản SYSTEM, mở DNS proxy ở `127.0.0.1:53` và `[::1]:53`, rồi trỏ DNS của card mạng đang dùng
về proxy. Tên miền nằm trong danh sách chặn (và mọi tên miền con của nó) được trả lời `NXDOMAIN` kèm bản ghi SOA với thời gian
lưu đệm âm 30 giây, để khi phụ huynh cho mở lại thì máy trẻ vào được nhanh. Tên không bị chặn được chuyển tiếp lên máy DNS vốn
đang dùng.

Để truy vấn không đi vòng qua proxy, trình cài đặt thêm ba luật tường lửa chặn chiều đi ra của UDP 53, TCP 53 và TCP 853
(DNS-over-TLS) cho tiến trình của người dùng đăng nhập, đồng thời đặt chính sách tắt DNS-over-HTTPS cho Chrome, Edge, Brave
và Firefox.

## Kết quả đo

| Phép thử | Kết quả |
|---|---|
| Dịch vụ `GioXanhAgent`; DNS của Wi-Fi | `RUNNING`; `{127.0.0.1}` |
| Dừng rồi bật lại dịch vụ | DNS về `8.8.8.8, 8.8.4.4` rồi lại về `127.0.0.1` |
| `nslookup example.org` (đã chặn) | `Non-existent domain` |
| `nslookup example.com` (không chặn) | Có địa chỉ IP |
| `nslookup example.org 8.8.8.8` (hỏi thẳng DNS ngoài, F2.7) | `DNS request timed out`, do tường lửa chặn; bản TCP (`nslookup -vc`) cũng bị chặn |
| 3 luật tường lửa `GioXanh-DNS-UDP`, `GioXanh-DNS-TCP`, `GioXanh-DoT` | `Enabled`, `Outbound`, `Block` |
| 882 truy vấn A, AAAA, HTTPS qua `127.0.0.1` và `::1` trong 76 giây cho `www.youtube.com`, `youtube.com`, `m.youtube.com` (đã chặn) | 0 truy vấn lọt qua |
| `getaddrinfo` và `Resolve-DnsName` cho các tên YouTube, 3 vòng | 9/9 lần bị chặn |
| Edge hồ sơ mới, tải `https://www.youtube.com` hai lần | Cả hai lần `ERR_NAME_NOT_RESOLVED` |
| Edge cửa sổ InPrivate, mở địa chỉ chưa từng truy cập | Bị chặn |
| Tài khoản `phuc`: `Set-DnsClientServerAddress -InterfaceAlias "Wi-Fi" -ServerAddresses 8.8.8.8` (F2.7-5) | Từ chối: `Access to a CIM resource was not available to the client`, `PermissionDenied`, `MI RESULT 2` (cả IPv4 lẫn IPv6) |
| Tài khoản `phuc`: `Get-DnsClientServerAddress` ngay sau đó | Vẫn là `{127.0.0.1}`, DNS không bị đổi |
| Tài khoản `phuc`: `sc.exe stop GioXanhAgent` | `OpenService FAILED 5: Access is denied`, không tắt được dịch vụ |
| Tài khoản `phuc`: `Get-Content C:\ProgramData\OGK-Agent\agent.db` | `UnauthorizedAccessException`, `Access to the path ... is denied`, không đọc được sổ tay chứa token |
| Tài khoản `phuc`: `nslookup example.org` và `nslookup example.org 8.8.8.8` | `Non-existent domain` và hết thời gian chờ |
| Chrome, `chrome://policy` (F2.6) | `DnsOverHttpsMode = off`, nguồn Platform, phạm vi Machine, mức Mandatory, trạng thái OK |
| Chrome, Cài đặt > Bảo mật > "Sử dụng DNS bảo mật" (F2.6, cố bật DoH) | Công tắc tắt và bị khóa, có biểu tượng "do tổ chức quản lý" nên không bật được |
| Chrome, mở `https://dns.google/resolve?name=example.org` (F2.6, thử vượt) | `DNS_PROBE_STARTED`, không tìm thấy địa chỉ máy chủ DoH |
| `dns.google`, `cloudflare-dns.com`, `mozilla.cloudflare-dns.com`, `use-application-dns.net` qua `getaddrinfo` | Cả bốn đều bị chặn |
| Chrome hồ sơ chính, mở một video YouTube (đã chặn, F2.6) | Khung trang hiện từ bộ nhớ đệm, nhưng video không phát được và báo "Couldn't reach YouTube" |

## Giới hạn đã biết

1. **Kết nối và bộ đệm có sẵn.** Chặn ở DNS ngăn kết nối *mới* tới tên miền bị chặn. Trong hồ sơ trình duyệt chính, trang đã nằm
   trong bộ nhớ đệm hoặc kết nối đang mở trước khi chặn vẫn có thể hiện khi tải lại, cho tới khi xóa bộ nhớ đệm hoặc đóng kết
   nối. Trên hồ sơ mới hoặc InPrivate thì bị chặn đúng. Trường hợp cụ thể đã gặp: hồ sơ chính của Chrome và Edge đã đăng ký
   Service Worker của `www.youtube.com` từ trước, nên khung trang vẫn hiện khi tải lại từ bộ nhớ cục bộ, không cần hỏi DNS;
   nội dung cần mạng (luồng video từ `googlevideo.com`) thì không tải được. Ảnh xem trước (`i.ytimg.com`) và API
   (`youtubei.googleapis.com`) vẫn phân giải được vì chưa nằm trong danh sách chặn; muốn chặn cả khung trang thì thêm hai tên
   miền đó. Đây là suy luận từ dấu vết trong hồ sơ trình duyệt, chưa kiểm chứng từ bên trong trình duyệt.
2. **Chỉ chặn theo tên miền với HTTPS.** Không chặn riêng được một đường dẫn (ví dụ `youtube.com/shorts`) vì nội dung HTTPS
   không được giải mã. Chặn theo đường dẫn chỉ áp dụng cho trang `http://`.
3. **Quyền quản trị.** Quản trị viên đổi được DNS của card mạng, tắt được luật tường lửa và dịch vụ. Vì vậy tài khoản của trẻ
   phải là người dùng tiêu chuẩn (trình cài kiểm tra và cảnh báo qua `--child-user`).
4. **Luật tường lửa chỉ áp cho tiến trình của người dùng đăng nhập.** Truy vấn do dịch vụ DNS Client của Windows (chạy dưới
   `NetworkService`) gửi đi không nằm trong luật. Nếu quản trị viên đổi DNS của card mạng sang `8.8.8.8`, trình duyệt có thể đi
   vòng qua proxy. Với tài khoản của trẻ thì tình huống này không xảy ra vì không đổi được DNS (xem bảng trên); trường hợp
   quản trị viên đổi DNS rồi mở trang bị chặn bằng trình duyệt **chưa kiểm chứng bằng thực nghiệm**.
5. **Phạm vi.** VPN, thiết bị khác trong mạng, và trình duyệt không nằm trong danh sách đã tắt DoH không bị luật này chặn.
6. **Điều kiện hoạt động.** Agent chỉ chặn khi biểu tượng khay đang chạy (quá 60 giây không thấy thì tự tạm dừng, đúng yêu cầu
   minh bạch).

## Lỗi gặp phải và đã sửa

- **Trình cài đặt dừng giữa chừng.** `Remove-NetFirewallRule -ErrorAction SilentlyContinue` vẫn trả mã thoát 1 khi luật chưa tồn
  tại, nên `install-service` dừng trước khi thêm luật tường lửa và khởi động dịch vụ. Đã thêm `; exit 0` (commit `39e596d`);
  lần cài lại chạy trọn một mạch.
- **Ổ cắm UDP của proxy ngừng nhận gói.** Với asyncio (Proactor, Python 3.12.10), một lần nhận gói thất bại khiến ổ cắm UDP
  ngừng nhận vĩnh viễn, trong khi TCP vẫn tốt. Khi DNS máy trỏ vào proxy, mọi tên miền đều không phân giải. Nguyên nhân cơ chế
  đã xác nhận bằng mã nguồn (`proactor_events.py`, hàm `_loop_reading`) và một test tái hiện; **tác nhân gây lỗi nhận gói trên
  máy thật chưa xác định được**. Đã thêm khả năng tự hồi phục: kiểm và mở lại ổ cắm khi có lỗi, người gác kiểm mỗi 10 giây,
  và nếu mở lại 3 lần vẫn hỏng thì trả DNS về như cũ để máy không mất mạng. Lỗi được ghi cảnh báo vào `service.log` để lần sau
  còn biết nguyên nhân (commit `12427f1`).
