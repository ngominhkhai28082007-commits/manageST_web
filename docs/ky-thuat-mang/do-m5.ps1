# M5: tat ngang tien trinh dich vu GioXanhAgent va do thoi gian tu song lai.
# Chay trong PowerShell QUAN TRI:  .\docs\ky-thuat-mang\do-m5.ps1
# Chi xem trang thai hien tai (khong tat gi):  .\docs\ky-thuat-mang\do-m5.ps1 -DryRun
# Do bang UDP truc tiep toi 127.0.0.1:53 (khong qua bo nho dem DNS Client), moi 100 ms.
param(
    [switch]$DryRun,
    [string]$Service = "GioXanhAgent",
    [string]$Adapter = "Wi-Fi",
    [string]$Open = "example.com",     # ten KHONG bi chan: phai ra NOERROR (0)
    [string]$Blocked = "example.org",  # ten DA bi chan trong chinh sach: phai ra NXDOMAIN (3)
    [int]$MaxSeconds = 150
)

function Get-Rcode([string]$Name) {
    # Tra ve rcode cua cau tra loi (0 = co, 3 = NXDOMAIN), hoac -1 neu proxy khong tra loi trong 300 ms.
    $bytes = New-Object System.Collections.Generic.List[byte]
    $bytes.AddRange([byte[]](0x12, 0x34, 0x01, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0))
    foreach ($label in $Name.Split(".")) {
        $bytes.Add([byte]$label.Length)
        $bytes.AddRange([Text.Encoding]::ASCII.GetBytes($label))
    }
    $bytes.AddRange([byte[]](0, 0, 1, 0, 1))
    $packet = $bytes.ToArray()
    $client = New-Object System.Net.Sockets.UdpClient
    $client.Client.ReceiveTimeout = 300
    try {
        $client.Connect("127.0.0.1", 53)
        [void]$client.Send($packet, $packet.Length)
        $from = New-Object System.Net.IPEndPoint([System.Net.IPAddress]::Any, 0)
        $reply = $client.Receive([ref]$from)
        if ($reply.Length -ge 12 -and $reply[0] -eq 0x12 -and $reply[1] -eq 0x34) { return ($reply[3] -band 0x0F) }
        return -1
    } catch { return -1 } finally { $client.Close() }
}

function Get-ServiceInfo {
    $text = (sc.exe queryex $Service) -join "`n"
    $state = if ($text -match "STATE\s+:\s+\d+\s+(\w+)") { $Matches[1] } else { "?" }
    $procId = if ($text -match "PID\s+:\s+(\d+)") { [int]$Matches[1] } else { 0 }
    [pscustomobject]@{ State = $state; Pid = $procId }
}

function Get-DnsNow { (Get-DnsClientServerAddress -InterfaceAlias $Adapter -AddressFamily IPv4).ServerAddresses -join "," }

$info = Get-ServiceInfo
"Truoc khi do: dich vu $($info.State), PID $($info.Pid), DNS $(Get-DnsNow)"
"  $Open -> rcode $(Get-Rcode $Open) (mong doi 0); $Blocked -> rcode $(Get-Rcode $Blocked) (mong doi 3)"
if ($DryRun) { return }
if ($info.State -ne "RUNNING" -or $info.Pid -eq 0) { "Dich vu chua RUNNING, khong do duoc."; return }

$oldPid = $info.Pid
$clock = [Diagnostics.Stopwatch]::StartNew()
taskkill /F /PID $oldPid | Out-Null
$tKilled = $clock.ElapsedMilliseconds
$tProxyDown = $null; $tNewPid = $null; $tOpenAgain = $null; $tBlockAgain = $null
$dnsDuring = $null
function Mark([string]$Text) { "{0,7} ms  {1}" -f $clock.ElapsedMilliseconds, $Text }
Mark "taskkill xong, bat dau do"
while ($clock.Elapsed.TotalSeconds -lt $MaxSeconds) {
    $openCode = Get-Rcode $Open
    $now = $clock.ElapsedMilliseconds
    if ($null -eq $tProxyDown -and $openCode -eq -1) { $tProxyDown = $now; $dnsDuring = Get-DnsNow; Mark "proxy ngung tra loi (DNS card: $dnsDuring)" }
    if ($null -ne $tProxyDown) {
        if ($null -eq $tNewPid) {
            $s = Get-ServiceInfo
            if ($s.State -eq "RUNNING" -and $s.Pid -ne 0 -and $s.Pid -ne $oldPid) { $tNewPid = $clock.ElapsedMilliseconds; $newPid = $s.Pid; Mark "dich vu RUNNING, PID moi $newPid" }
        }
        if ($null -eq $tOpenAgain -and $openCode -eq 0) { $tOpenAgain = $now; Mark "proxy tra loi lai ($Open -> NOERROR)" }
        if ($null -ne $tOpenAgain -and $null -eq $tBlockAgain -and (Get-Rcode $Blocked) -eq 3) { $tBlockAgain = $clock.ElapsedMilliseconds; Mark "chan tro lai ($Blocked -> NXDOMAIN)" }
    }
    if ($null -ne $tBlockAgain) { break }
    Start-Sleep -Milliseconds 100
}

""
"=== Ket qua M5 (moc 0 = luc bam taskkill) ==="
"PID cu $oldPid, PID moi $(if ($null -ne $tNewPid) { $newPid } else { 'chua co' })"
"taskkill xong:                                    $tKilled ms"
"Proxy ngung tra loi:                              $(if ($null -ne $tProxyDown) { "$tProxyDown ms" } else { 'khong thay ngung' })"
"Dich vu RUNNING voi PID moi:                      $(if ($null -ne $tNewPid) { "$tNewPid ms" } else { 'khong thay' })"
"Proxy tra loi lai ($Open -> NOERROR):  $(if ($null -ne $tOpenAgain) { "$tOpenAgain ms" } else { 'khong thay' })"
"Chan tro lai ($Blocked -> NXDOMAIN):              $(if ($null -ne $tBlockAgain) { "$tBlockAgain ms" } else { 'khong thay' })"
if ($null -ne $tProxyDown -and $null -ne $tOpenAgain) { "Cua so mat DNS (proxy chet -> tra loi lai):        $($tOpenAgain - $tProxyDown) ms" }
"DNS cua card mang luc proxy chet: $dnsDuring; hien tai: $(Get-DnsNow)"
sc.exe qfailure $Service | Select-String "RESTART"
