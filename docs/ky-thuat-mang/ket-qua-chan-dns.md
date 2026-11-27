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
| `taskkill /F` tiến trình dịch vụ, lần hỏng thứ 2 trong ngày (M5; chờ 5 giây theo Service Recovery) | Proxy ngừng trả lời sau 244 ms; dịch vụ `RUNNING` với PID mới (`37632` thành `404`) sau **5,5 giây**. Mốc proxy trả lời lại không đo được lần này (lỗi script, đã sửa) |
| `taskkill /F` lần hỏng thứ 3 trong ngày (M5; chờ 60 giây) | Proxy ngừng sau 306 ms; dịch vụ `RUNNING` (PID `404` thành `37988`) sau **60,6 giây**; proxy trả lời lại sau 63,3 giây; tên bị chặn ra NXDOMAIN lại ngay khi proxy trả lời (63,3 giây). Cửa sổ mất DNS: **63 giây** |
| DNS của card mạng trong lúc proxy chết (M5) | Vẫn là `127.0.0.1` (dịch vụ chết ngang thì không có ai trả DNS về), nên cả máy không phân giải được tên nào trong cả khoảng đó |
| 882 truy vấn A, AAAA, HTTPS qua `127.0.0.1` và `::1` trong 76 giây cho `www.youtube.com`, `youtube.com`, `m.youtube.com` (đã chặn) | 0 truy vấn lọt qua |
| `getaddrinfo` và `Resolve-DnsName` cho các tên YouTube, 3 vòng | 9/9 lần bị chặn |
| Edge hồ sơ mới, tải `https://www.youtube.com` hai lần | Cả hai lần `ERR_NAME_NOT_RESOLVED` |
| Edge cửa sổ InPrivate, mở địa chỉ chưa từng truy cập | Bị chặn |
| Tài khoản `phuc`: `Set-DnsClientServerAddress -InterfaceAlias "Wi-Fi" -ServerAddresses 8.8.8.8` (F2.7-5) | Từ chối: `Access to a CIM resource was not available to the client`, `PermissionDenied`, `MI RESULT 2` (cả IPv4 lẫn IPv6) |
| Tài khoản `phuc`: `Get-DnsClientServerAddress` ngay sau đó | Vẫn là `{127.0.0.1}`, DNS không bị đổi |
| Tài khoản `phuc`: `sc.exe stop GioXanhAgent` | `OpenService FAILED 5: Access is denied`, không tắt được dịch vụ |
| Tài khoản `phuc`: `Get-Content C:\ProgramData\OGK-Agent\agent.db` | `UnauthorizedAccessException`, `Access to the path ... is denied`, không đọc được sổ tay chứa token |
| Tài khoản `phuc`: `Set-Content C:\ProgramData\OGK-Agent\thu.txt` (tạo file mới, F5.7) | `Access to the path ... is denied`, `UnauthorizedAccessException` |
| Tài khoản `phuc`: `Remove-Item C:\ProgramData\OGK-Agent\local_api.json` (xóa, F5.7) | `Cannot remove item ...: Access to the path ... is denied` |
| Tài khoản `phuc`: `Set-Content C:\ProgramData\OGK-Agent\local_api.json` (ghi đè, F5.7) | `Access to the path ... is denied` |
| `icacls C:\ProgramData\OGK-Agent` (F5.7) | `BUILTIN\Users:(RX)` chỉ trên thư mục (không kế thừa xuống tệp); `Administrators` và `SYSTEM` `(OI)(CI)(F)` toàn quyền |
| `icacls` trên `local_api.json` và `agent.db` (F5.7) | `local_api.json`: `Users:(R)` chỉ đọc; `agent.db`: tài khoản `phuc` không đọc được cả bảng quyền (`Access is denied`) |
| Tài khoản `phuc`: `nslookup example.org` và `nslookup example.org 8.8.8.8` | `Non-existent domain` và hết thời gian chờ |
| Chrome, `chrome://policy` (F2.6) | `DnsOverHttpsMode = off`, nguồn Platform, phạm vi Machine, mức Mandatory, trạng thái OK |
| Chrome, Cài đặt > Bảo mật > "Sử dụng DNS bảo mật" (F2.6, cố bật DoH) | Công tắc tắt và bị khóa, có biểu tượng "do tổ chức quản lý" nên không bật được |
| Chrome, mở `https://dns.google/resolve?name=example.org` (F2.6, thử vượt) | `DNS_PROBE_STARTED`, không tìm thấy địa chỉ máy chủ DoH |
| `dns.google`, `cloudflare-dns.com`, `mozilla.cloudflare-dns.com`, `use-application-dns.net` qua `getaddrinfo` | Cả bốn đều bị chặn |
| `nslookup www.google.com 127.0.0.1` (F2.5, sau bản sửa ổ cắm UDP) | `Name: forcesafesearch.google.com`, `Aliases: www.google.com` |
| `nslookup www.bing.com 127.0.0.1` (F2.5) | `Name: strict.bing.com`, `Aliases: www.bing.com` |
| `nslookup duckduckgo.com 127.0.0.1` (F2.5) | `Name: safe.duckduckgo.com`, `Aliases: duckduckgo.com` |
| `nslookup example.com 127.0.0.1` (F2.5, đối chứng, không nằm trong danh sách ép) | Địa chỉ bình thường, không có `Aliases` |
| Chrome ẩn danh, `google.com/preferences` (F2.5) | Mục "Tìm kiếm an toàn" có biểu tượng ổ khóa và ghi "Tính năng lọc đang bật", không có công tắc để tắt |
| Edge InPrivate, `bing.com/account/general` (F2.5) | Mục SafeSearch không có lựa chọn nào để đổi; dòng giải thích ghi "Your country or region requires a strict Bing SafeSearch setting" |
| Cùng trang Bing, sau khi `sc.exe stop GioXanhAgent` (đối chứng F2.5; DNS về `8.8.8.8, 8.8.4.4`) | Hiện đủ ba lựa chọn Strict, Moderate, Off và đang để Moderate: việc khóa SafeSearch ở Bing là do proxy, không phải quy định quốc gia |
| Chrome hồ sơ chính, mở một video YouTube (đã chặn, F2.6) | Khung trang hiện từ bộ nhớ đệm, nhưng video không phát được và báo "Couldn't reach YouTube" |

## M1: bắt gói bằng Wireshark (26/11/2026)

Máy Windows 11, dịch vụ `GioXanhAgent` cài bằng `install-service --enforce --child-user phuc`, DNS của Wi-Fi là `127.0.0.1`,
danh sách chặn có `example.org`. Wireshark 4 kèm Npcap, chạy bằng quyền quản trị, bắt **cùng lúc hai card**: "Adapter for
loopback traffic capture" (luồng giữa máy và proxy) và Wi-Fi (luồng ra mạng). Bộ lọc hiển thị `dns.qry.name contains "example"`.
Mỗi thí nghiệm bắt lại từ đầu, chạy `ipconfig /flushdns` rồi `nslookup`.

| Thí nghiệm | Thấy trên Wireshark | Ảnh |
|---|---|---|
| 1. `nslookup example.org` (bị chặn) | 8 gói, **tất cả** `127.0.0.1 → 127.0.0.1` trên card loopback: 4 cặp hỏi và đáp (A, AAAA, mỗi loại hai lần), ID khớp từng cặp (`0x0002` đến `0x0005`). Gói đáp: `Flags 0x8183`, `Reply code: No such name (3)`, `Answer RRs: 0`, một bản ghi SOA `blocked.gioxanh.invalid` (thời gian lưu đệm âm 30 giây), trả lời sau 3,4 ms. **Không có gói nào cho tên này trên card Wi-Fi** | `anh/m1-ten-bi-chan-danh-sach.png`, `anh/m1-ten-bi-chan-giai-ma.png` |
| 2. `nslookup example.com` (được phép) | Bản ghi A: máy hỏi proxy qua loopback (55,692 s), proxy hỏi tiếp `8.8.8.8` qua Wi-Fi từ `192.168.10.35` (55,696 s), 8.8.8.8 trả lời `172.66.147.243`, `104.20.23.154` (55,820 s), proxy trả lại máy qua loopback (55,821 s). Bản ghi AAAA đi y hệt (8.8.8.8 trả lời sau 128 ms, `Flags 0x8180 No error`, `Answer RRs: 2`). Phần proxy tự xử lý khoảng 1 ms; phần lớn thời gian là đường ra 8.8.8.8 | `anh/m1-ten-duoc-phep-danh-sach.png`, `anh/m1-ten-duoc-phep-giai-ma.png` |

Trước khi chụp đã kiểm lại bằng `tshark` (bắt hai card, bộ lọc giống trên) và ra cùng kết quả. Ảnh thí nghiệm 2 có địa chỉ MAC
của router và card Wi-Fi ở dòng "Ethernet II" (chỉ là thông tin mạng nội bộ).

**Hai điều gặp khi chuẩn bị:**
- Cài dịch vụ khi đang đăng nhập sẵn thì biểu tượng khay chưa chạy (khay chỉ tự bật lúc đăng nhập), nên sau 60 giây agent tự
  dừng và không nhận chính sách mới: `example.org` vẫn phân giải được dù server đã lưu. Bật khay
  (`pythonw -m ogk_agent tray`) hoặc đăng xuất rồi đăng nhập lại là agent làm tiếp. Đúng thiết kế (giới hạn 6 bên dưới).
- Chặn `www.facebook.com` không chặn `facebook.com` hay `m.facebook.com` (quy tắc khớp tên đó và tên con của nó, không khớp tên
  cha). Đổi sang chặn `facebook.com` thì cả `www.` lẫn `m.` đều ra NXDOMAIN, nhưng trình duyệt đang mở trang vẫn vào được,
  nhiều khả năng do dùng lại kết nối HTTPS và bộ nhớ đệm cũ (giới hạn 1).

## M3: vượt rào bằng VPN Cloudflare WARP (27/11/2026)

Cùng máy, dịch vụ `GioXanhAgent` đang chạy với `--enforce`; khay Giờ Xanh đang chạy (agent ghi sự kiện tới 08:35:49, mà thiếu khay quá
60 giây thì agent tự dừng), nhưng biểu tượng nằm ngoài phần khay thấy được trong ảnh. Danh sách chặn của trẻ
(chính sách bản 30) có `example.org` và `facebook.com`. Ứng dụng Cloudflare One Client (WARP) **đã cài sẵn từ trước** (dịch vụ
`CloudflareWARP` chạy `warp-svc.exe` dưới LocalSystem, tự khởi động). Phép thử làm trên tài khoản Windows `Ngo Minh Khai`, tài
khoản này thuộc nhóm Administrators. Giờ dưới đây là giờ Việt Nam; dữ liệu lấy từ bảng `usage_events` và `audit` của máy chủ.

| Giờ | Sự kiện |
|---|---|
| 08:31:15 | WARP chưa bật: Edge mở `facebook.com`, agent ghi `blocked_domain facebook.com` |
| 08:31:29 | Agent ghi ứng dụng `cloudflare warp` được mở |
| 08:31:34 | Lần chặn `facebook.com` **cuối cùng**; sau mốc này không còn sự kiện chặn nào |
| 08:31:48 | Máy chủ ghi nhật ký "Phát hiện ứng dụng mới: cloudflare warp" (người ghi: hệ thống), phụ huynh thấy được |
| 08:34:57 | Phụ huynh mở Báo cáo và Nhật ký truy cập (hai thao tác này cũng được ghi nhật ký) |
| 08:35:42 | WARP báo **Connected**, Edge tải được `https://www.facebook.com` (ảnh `anh/m3-vpn-warp.png`, đã làm mờ tên và ảnh tài khoản Facebook) |
| 08:35:49 | Máy vẫn **Trực tuyến** trên web phụ huynh (heartbeat đi qua đường hầm bình thường) |

Kiểm tra thêm lúc 08:37, WARP vẫn bật: `Get-DnsClientServerAddress` cho thấy DNS của **Wi-Fi** và của card ảo `CloudflareWARP`
đều là `127.0.2.2, 127.0.2.3` (bộ phân giải cục bộ của WARP), không còn là `127.0.0.1`. `Resolve-DnsName facebook.com` trả về
`57.145.12.1`, tức địa chỉ thật chứ không phải NXDOMAIN. Vậy trang mở được vì DNS đã bỏ qua proxy, không phải do bộ nhớ đệm
của trình duyệt (giới hạn 1).

**Kết quả: vượt được** phần chặn tên miền. WARP thay DNS của card bằng bộ phân giải riêng, rồi gửi truy vấn ra Cloudflare qua
đường hầm từ dịch vụ chạy dưới LocalSystem. Luật tường lửa cổng 53/853 (F2.7) chỉ áp cho tiến trình của người dùng đăng nhập nên
không chặn được dịch vụ này.

**Vẫn còn tác dụng:** đếm giờ, quota, khóa máy, chặn ứng dụng chạy trên máy nên không phụ thuộc DNS; máy vẫn trực tuyến; phụ
huynh thấy dòng nhật ký "Phát hiện ứng dụng mới: cloudflare warp", và số lượt bị chặn ngừng tăng.

**Chưa rõ, cần làm tiếp:**
- `DnsKeeper` lẽ ra phải thấy DNS của Wi-Fi không còn là `127.0.0.1` và trỏ lại sau tối đa 15 giây; lúc kiểm (08:37) DNS vẫn là
  của WARP. `service.log` nằm trong ProgramData chỉ quản trị viên đọc; ngày 27/11 phiên làm việc không có quyền quản trị
  nên vẫn chưa đọc được, chưa biết agent có trỏ lại rồi bị WARP ghi đè, hay không chạy bước này.
- Chưa thử lại trên tài khoản tiêu chuẩn `phuc`. Cài WARP cần quyền quản trị (cài dịch vụ và card mạng ảo); khi đã cài sẵn thì
  bấm Connect thường không đòi quyền quản trị, nhưng điều này **suy ra, chưa thử**.
- Chưa thử chặn ứng dụng `cloudflare warp` từ web phụ huynh. Agent sẽ đóng cửa sổ giao diện, nhưng đường hầm do `warp-svc.exe`
  (LocalSystem) giữ, nên đóng giao diện có thể không ngắt VPN.

**Đối phó hoặc lý do chấp nhận:** chấp nhận như giới hạn của lọc DNS (mục 6, M3 của báo cáo mạng). Không can thiệp sâu vào lưu
lượng của cả máy (chặn mọi VPN, giải mã TLS) vì như thế là kiểm soát toàn bộ mạng của máy và vượt mục đích đã công bố. Ba lớp đang
có: trẻ là người dùng tiêu chuẩn thì không cài được VPN mới (F5.7); phụ huynh thấy ứng dụng mới sau khoảng 20 giây; các
giới hạn về thời gian vẫn áp dụng.

## M3: Safe Mode (27/11/2026)

Làm bằng `docs/ky-thuat-mang/do-m3-safemode.ps1`, chạy trong cửa sổ PowerShell quản trị: `-ChuanBi` đặt lần khởi động kế tiếp vào
Safe Mode with Networking (`bcdedit /set {current} safeboot network`), đăng ký một bước chạy một lần khi đăng nhập
(`RunOnce`, tên bắt đầu bằng `*` để chạy được cả trong Safe Mode) rồi khởi động lại. Trong Safe Mode, bước đó **trả chế độ khởi
động về bình thường trước tiên**, ghi trạng thái vào `du-lieu-do/m3_safe_mode.txt` và khởi động lại. Phép thử làm trên tài khoản
Windows `Ngo Minh Khai` (Administrators), vì Safe Mode không nhận PIN, phải đăng nhập bằng mật khẩu tài khoản. Chưa thử đường
Shift + Restart, và chưa thử bằng tài khoản tiêu chuẩn `phuc`.

Ghi lúc 09:49:27 (`SAFEBOOT_OPTION=NETWORK`), tệp ghi xong 09:49:40:

| Kiểm tra | Kết quả trong Safe Mode |
|---|---|
| Dịch vụ `GioXanhAgent` | **STOPPED**, mã thoát 1084 (0x43C, "dịch vụ này không chạy được trong Safe Mode") |
| Tiến trình `python`, `pythonw` | Không có: không có agent lẫn khay |
| `Dnscache`, `MpsSvc` (tường lửa), `BFE` | Đang chạy (nằm trong danh sách khởi động của Safe Mode) |
| `CloudflareWARP` | Dừng |
| Ba luật tường lửa của Giờ Xanh (UDP 53, TCP 53, TCP 853) | Vẫn bật, hành động Block |
| DNS của card mạng | Chỉ có `Ethernet`, `vEthernet (WSL)` và `Loopback`, cả ba không có máy chủ DNS; **không có card Wi-Fi** |
| `nslookup example.org` (đang bị chặn) và `example.com` (được phép) | Cả hai "No response from server" (máy chủ mặc định `fec0:0:0:ffff::1`) |
| `nslookup example.org 8.8.8.8` | Hết thời gian chờ |
| `Resolve-DnsName www.facebook.com` | Hết thời gian chờ |
| Kết nối thẳng `1.1.1.1:443` | `TcpTestSucceeded: False` |

Đến 09:52 máy đã về chế độ thường (hai tiến trình `pythonw` khởi động 09:52:26); kiểm lại sau đó: dịch vụ `GioXanhAgent` đang
chạy và DNS của Wi-Fi là `127.0.0.1`.

**Kết quả: Safe Mode tắt agent.** Dịch vụ không khởi động được, nên chặn ứng dụng, đếm giờ, khóa máy và DNS proxy đều ngừng trong
lúc máy ở Safe Mode. Điều **không** xảy ra trên máy này là trẻ ra mạng tự do: bộ điều hợp Wi-Fi không được nạp ở Safe Mode nên
không có đường mạng nào (cả `1.1.1.1:443` cũng không tới được). Trên máy dùng cáp mạng có driver nạp được ở Safe Mode with
Networking thì kết luận có thể khác; điều đó **chưa thử**. Nếu card còn trỏ DNS về `127.0.0.1` trong khi proxy không chạy thì
không tên nào phân giải được (suy ra, chưa thử).

**Sửa lại điều báo cáo đã ghi sai.** Bảng 6 và M3.6 của báo cáo mạng từng ghi "dịch vụ khai báo SafeBoot" và "agent ghi nhận
khoảng trống". Kiểm tra ngày 27/11: `GioXanhAgent` **không** có khóa `SafeBoot\Minimal` hay `SafeBoot\Network`, mã cũng không
có bước đăng ký đó, và agent không ghi sự kiện "khoảng trống" nào. Phần phụ huynh thấy là máy đổi sang "Ngoại tuyến" khi
không còn heartbeat (đo ở M3.9: 167 giây). Lần thử này **chưa kiểm được phía phụ huynh**: máy chủ thử không chạy sau 09:48:17
nên không có dữ liệu để xem. Giờ dùng trong lúc ở Safe Mode không được tính.

**Đối phó hoặc lý do chấp nhận:** chấp nhận, và cố ý **không** đăng ký dịch vụ vào SafeBoot. Safe Mode là đường hợp pháp để
quản trị viên sửa máy hoặc gỡ phần mềm; một dịch vụ cố chạy cả trong Safe Mode là một dạng chống gỡ cài đặt, điều Quy định 4 và
đề đều cấm. Vào Safe Mode bằng cách này cần mật khẩu của tài khoản quản trị (PIN không dùng được), nên cùng một biện pháp với M3.8:
trẻ dùng tài khoản tiêu chuẩn thì không tự vào được. Phụ huynh nên đặt mật khẩu quản trị mạnh và không cho tài khoản của trẻ
thuộc Administrators; mật khẩu BIOS và mã hóa ổ đĩa là việc cấu hình máy của phụ huynh.

## Giới hạn đã biết

1. **Kết nối và bộ đệm có sẵn.** Chặn ở DNS ngăn kết nối *mới* tới tên miền bị chặn. Trong hồ sơ trình duyệt chính, trang đã nằm
   trong bộ nhớ đệm hoặc kết nối đang mở trước khi chặn vẫn có thể hiện khi tải lại, cho tới khi xóa bộ nhớ đệm hoặc đóng kết
   nối. Trên hồ sơ mới hoặc InPrivate thì bị chặn đúng. Trường hợp cụ thể đã gặp: hồ sơ chính của Chrome và Edge đã đăng ký
   Service Worker của `www.youtube.com` từ trước, nên khung trang vẫn hiện khi tải lại từ bộ nhớ cục bộ, không cần hỏi DNS;
   nội dung cần mạng (luồng video từ `googlevideo.com`) thì không tải được. Ảnh xem trước (`i.ytimg.com`) và API
   (`youtubei.googleapis.com`) vẫn phân giải được vì chưa nằm trong danh sách chặn; muốn chặn cả khung trang thì thêm hai tên
   miền đó. Đây là suy luận từ dấu vết trong hồ sơ trình duyệt, chưa kiểm chứng từ bên trong trình duyệt. Ngày 26/11 gặp lại
   với Facebook: sau khi chặn `facebook.com`, cả DNS của Windows lẫn proxy đều trả "DNS name does not exist", nhưng cửa sổ trình
   duyệt đang mở vẫn tải được trang. Lý do có thể: Chrome và Edge dùng chung một kết nối HTTP/2 cho các tên cùng IP và cùng chứng
   chỉ, và có bộ nhớ DNS riêng (chưa kiểm từ bên trong trình duyệt). Cách thử đúng: cửa sổ ẩn danh mới, hoặc
   `chrome://net-internals` (Clear host cache, Flush socket pools) trước khi mở lại trang.
2. **Chỉ chặn theo tên miền với HTTPS.** Không chặn riêng được một đường dẫn (ví dụ `youtube.com/shorts`) vì nội dung HTTPS
   không được giải mã. Chặn theo đường dẫn chỉ áp dụng cho trang `http://`.
3. **Quyền quản trị.** Quản trị viên đổi được DNS của card mạng, tắt được luật tường lửa và dịch vụ. Vì vậy tài khoản của trẻ
   phải là người dùng tiêu chuẩn (trình cài kiểm tra và cảnh báo qua `--child-user`).
4. **Luật tường lửa chỉ áp cho tiến trình của người dùng đăng nhập.** Truy vấn do dịch vụ DNS Client của Windows (chạy dưới
   `NetworkService`) gửi đi không nằm trong luật. **Đã kiểm chứng (23/11, 13:38):** sau khi máy kết nối lại Wi-Fi
   (`HCMUS-Public 2`, lúc 13:30:37), DNS của card quay về `10.126.0.1` do mạng cấp; lúc đó `getaddrinfo` phân giải được cả
   `example.org` và `www.youtube.com` (đã chặn) trong khi `nslookup` vẫn hết giờ vì luật tường lửa. Nghĩa là chỉ cần DNS của card
   không còn là `127.0.0.1` thì tên bị chặn lọt qua. Bản agent lúc đó chỉ trỏ DNS một lần lúc khởi động, nên bộ lọc im lặng ngừng
   hoạt động cho tới khi dịch vụ khởi động lại; đổi mạng xảy ra mà không cần ai làm gì. **Đã sửa:** `DnsKeeper` (system_dns.py) kiểm
   DNS của card mỗi 15 giây khi proxy đang trả lời, card nào không còn trỏ về proxy thì trỏ lại (card mới xuất hiện được ghi vào bản
   sao lưu để lúc trả lại còn biết trả về đâu), và đưa DNS do mạng mới cấp lên đầu danh sách thượng nguồn của proxy. Có test. **Đã thử
   lại trên máy thật (23/11, 14:02):** `Set-DnsClientServerAddress -InterfaceAlias "Wi-Fi" -ResetServerAddresses` (giả lập mạng đổi)
   làm DNS về `10.126.0.1`; `service.log` ghi `DNS của Wi-Fi không còn trỏ về proxy (mạng đổi?): đã trỏ lại.` lúc 14:02:42, không
   khởi động lại gì; sau đó DNS là `127.0.0.1` và `example.org`, `www.youtube.com` lại báo "No such host is known".
5. **Phạm vi.** VPN, thiết bị khác trong mạng, và trình duyệt không nằm trong danh sách đã tắt DoH không bị luật này chặn.
   VPN đã thử thật ngày 27/11 với Cloudflare WARP: vượt được phần chặn tên miền (mục M3 ở trên). Safe Mode cũng đã thử
   27/11: dịch vụ không chạy (mục M3: Safe Mode).
6. **Điều kiện hoạt động.** Agent chỉ chặn khi biểu tượng khay đang chạy (quá 60 giây không thấy thì tự tạm dừng, đúng yêu cầu
   minh bạch).
7. **Thời gian tự sống lại của dịch vụ (M5).** Service Recovery chạy lại dịch vụ sau 5 giây ở lần hỏng thứ 1 và 2, nhưng **60 giây ở lần
   thứ 3** (số lần hỏng chỉ đếm lại sau 24 giờ không hỏng). Trong lúc dịch vụ chết ngang, DNS của card vẫn trỏ vào proxy đã chết nên
   cả máy không vào được trang nào (đã đo: 63 giây ở lần thứ 3; ước tính cỡ 8 giây ở lần 1 và 2 = 5,5 giây dựng lại dịch vụ cộng
   khoảng 2,6 giây để proxy trả lời, con số này **suy ra, chưa đo trọn**). Chỉ quản trị viên mới tắt ngang được tiến trình SYSTEM;
   với trẻ thì chỉ gặp khi chương trình tự sập. Cách giảm: đặt lần hỏng thứ 3 cũng chờ 5 giây, hoặc rút ngắn thời gian đếm lại.

## Lỗi gặp phải và đã sửa

- **Trình cài đặt dừng giữa chừng.** `Remove-NetFirewallRule -ErrorAction SilentlyContinue` vẫn trả mã thoát 1 khi luật chưa tồn
  tại, nên `install-service` dừng trước khi thêm luật tường lửa và khởi động dịch vụ. Đã thêm `; exit 0` (commit `39e596d`);
  lần cài lại chạy trọn một mạch.
- **Ổ cắm UDP của proxy ngừng nhận gói.** Với asyncio (Proactor, Python 3.12.10), một lần nhận gói thất bại khiến ổ cắm UDP
  ngừng nhận vĩnh viễn, trong khi TCP vẫn tốt. Khi DNS máy trỏ vào proxy, mọi tên miền đều không phân giải. Nguyên nhân cơ chế
  đã xác nhận bằng mã nguồn (`proactor_events.py`, hàm `_loop_reading`) và một test tái hiện. Đã thêm khả năng tự hồi phục: kiểm
  và mở lại ổ cắm khi có lỗi, người gác kiểm mỗi 10 giây, và nếu mở lại 3 lần vẫn hỏng thì trả DNS về như cũ để máy không mất
  mạng; lỗi được ghi cảnh báo vào `service.log` (commit `12427f1`).
- **Nguyên nhân thật của lỗi nhận gói (`service.log`, 23/11 lúc 12:46).** Lần sau đó người gác ghi được: `ConnectionResetError
  10054` khi proxy nhận gói. Đây là hành vi của Windows: proxy trả lời một máy hỏi đã đóng cổng (ví dụ `nslookup` đã hết giờ và
  thoát) nên nhận ICMP "cổng không tồn tại", và lần nhận gói kế tiếp của chính proxy báo 10054. Test ở mức hệ điều hành xác nhận
  ổ cắm UDP trần cũng bị. Tiếp đó việc mở lại ổ cắm báo `WinError 10048` (cổng còn bị giữ) 15 lần liền: asyncio quăng ngoại lệ ngay
  lúc đóng nên ổ cắm cũ không bao giờ được đóng, người gác bỏ cuộc và trả DNS về `8.8.8.8` (cơ chế tự cứu hoạt động đúng, máy không
  mất mạng, chỉ tạm thời không lọc). Đã sửa hai chỗ: tắt `SIO_UDP_CONNRESET` trên ổ cắm để Windows không báo 10054 giả, và proxy tự
  tạo ổ cắm UDP để đóng thẳng khi mở lại (commit `4fbbc1f`). Ngày 26/11 dịch vụ được cài lại với bản đã sửa và proxy trả lời
  đúng trong suốt buổi bắt gói Wireshark (mục M1): tên bị chặn ra NXDOMAIN, tên được phép đi lên `8.8.8.8`. Chưa cố ý tái hiện
  lỗi 10054 (để `nslookup` hết giờ rồi thoát, sau đó hỏi tiếp) để kiểm riêng bản sửa này.
