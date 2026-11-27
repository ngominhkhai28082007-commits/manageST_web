# M3.6: thu Safe Mode tren may that, khong can go lenh trong Safe Mode.
#
#   Chuan bi (cua so PowerShell QUAN TRI, che do thuong):
#     powershell -ExecutionPolicy Bypass -File do-m3-safemode.ps1 -ChuanBi
#   -> dat lan khoi dong ke tiep vao Safe Mode with Networking, dang ky buoc do chay mot lan khi dang nhap, khoi dong lai sau 60 giay.
#
#   Trong Safe Mode: dang nhap bang tai khoan quan tri (mat khau, PIN thuong khong dung duoc). Script tu chay:
#     1. TRA che do khoi dong ve binh thuong TRUOC TIEN (bcdedit /deletevalue safeboot),
#     2. ghi trang thai dich vu, DNS, tuong lua, ket qua nslookup vao du-lieu-do\m3_safe_mode.txt,
#     3. khoi dong lai binh thuong sau 120 giay.
#
#   Neu may van vao Safe Mode o lan sau: Win+R, msconfig, tab Boot, bo chon "Safe boot", OK, khoi dong lai.
#   Hoac (quan tri): bcdedit /deletevalue {current} safeboot
param([switch]$ChuanBi, [switch]$Do)

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$out = Join-Path $here 'du-lieu-do\m3_safe_mode.txt'
$runOnce = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnce'
$name = '*GioXanhThuSafeMode'   # dau * de RunOnce chay ca trong Safe Mode

if ($ChuanBi) {
    $cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$($MyInvocation.MyCommand.Path)`" -Do"
    New-ItemProperty -Path $runOnce -Name $name -Value $cmd -PropertyType String -Force | Out-Null
    bcdedit /set '{current}' safeboot network
    if ($LASTEXITCODE -ne 0) { Remove-ItemProperty -Path $runOnce -Name $name; throw 'bcdedit that bai, khong khoi dong lai.' }
    "Da dat Safe Mode with Networking cho lan khoi dong ke tiep. May khoi dong lai sau 60 giay (huy: shutdown /a)."
    shutdown /r /t 60 /c 'Gio Xanh: khoi dong vao Safe Mode de thu M3.6. Dang nhap bang mat khau tai khoan quan tri.'
    exit
}

if ($Do) {
    function Log([string]$title, [scriptblock]$body) {
        Add-Content $out "`r`n=== $title"
        try { & $body 2>&1 | Out-String -Width 200 | Add-Content $out } catch { Add-Content $out "LOI: $_" }
    }
    Set-Content $out "M3.6 Safe Mode, ghi tu dong"
    Log 'Tra che do khoi dong ve binh thuong' { bcdedit /deletevalue '{current}' safeboot }
    Log 'Thoi diem, che do, nguoi dung' { Get-Date -Format o; "SAFEBOOT_OPTION=$env:SAFEBOOT_OPTION"; whoami }
    Log 'Dich vu GioXanhAgent' { sc.exe query GioXanhAgent }
    Log 'Dich vu lien quan (DNS Client, tuong lua, WARP)' { Get-Service Dnscache, MpsSvc, BFE, CloudflareWARP -ErrorAction SilentlyContinue | Format-Table Name, Status -AutoSize }
    Log 'Tien trinh agent va khay (python, pythonw)' { Get-Process python*, pythonw* -ErrorAction SilentlyContinue | Format-Table Id, ProcessName, Path -AutoSize }
    Log 'DNS cua card mang' { Get-DnsClientServerAddress -AddressFamily IPv4 | Format-Table InterfaceAlias, ServerAddresses -AutoSize }
    Log 'Luat tuong lua Gio Xanh' { Get-NetFirewallRule -DisplayName 'Gio Xanh*' | Format-Table DisplayName, Enabled, Action -AutoSize }
    Log 'nslookup example.org (ten bi chan)' { nslookup -timeout=3 -retry=1 example.org }
    Log 'nslookup example.com (ten duoc phep)' { nslookup -timeout=3 -retry=1 example.com }
    Log 'nslookup example.org 8.8.8.8 (hoi thang DNS ngoai)' { nslookup -timeout=3 -retry=1 example.org 8.8.8.8 }
    Log 'Resolve-DnsName www.facebook.com (qua DNS Client cua Windows)' { Resolve-DnsName www.facebook.com -Type A -QuickTimeout }
    Log 'Ket noi thang bang dia chi IP 1.1.1.1:443' { Test-NetConnection 1.1.1.1 -Port 443 -WarningAction SilentlyContinue | Format-List ComputerName, RemotePort, TcpTestSucceeded }
    Log 'Xong' { Get-Date -Format o }
    shutdown /r /t 120 /c 'Gio Xanh: da ghi xong ket qua Safe Mode. May khoi dong lai binh thuong sau 2 phut.'
}
