# Dựng thư mục nộp bài theo mục 8 của đề, lấy đúng nội dung của commit hiện tại (chỉ tệp Git theo dõi).
# Cách chạy (từ gốc kho):
#   powershell -ExecutionPolicy Bypass -File docs\ra-soat\dung-thu-muc-nop.ps1
#   powershell -ExecutionPolicy Bypass -File docs\ra-soat\dung-thu-muc-nop.ps1 -Dst D:\Nop\GioXanh -Video D:\Quay\video.mp4 -Force
# Kết quả: thư mục $Dst (agent, server, dashboard, docs, tests, demo, README.md) và tệp nén $Dst.zip.
# Cuối cùng script liệt kê những chỗ còn để trống, để nhóm điền trước khi nộp.
param(
    [string]$Dst = 'D:\Nop\GioXanh',
    [string]$Video = '',
    [switch]$Force
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

if (git -C $repo status --porcelain --untracked-files=no) {
    Write-Warning 'Kho có thay đổi chưa commit. Bản nộp lấy theo commit hiện tại, KHÔNG gồm các thay đổi đó.'
}
if (Test-Path $Dst) {
    if (-not $Force) { throw "$Dst đã có. Chạy lại với -Force để xóa và dựng lại." }
    Remove-Item $Dst -Recurse -Force
}
New-Item -ItemType Directory $Dst | Out-Null

# 1. Mã và tài liệu: đúng các tệp Git theo dõi ở commit hiện tại (không có .venv, node_modules, cơ sở dữ liệu, khóa thật).
$zip = Join-Path $env:TEMP 'gioxanh-ban-nop.zip'
git -C $repo archive --format=zip -o $zip HEAD
Expand-Archive $zip $Dst
Remove-Item $zip
Remove-Item (Join-Path $Dst '.claude') -Recurse -Force -ErrorAction SilentlyContinue

# 1b. Đề đặt tên thư mục giao diện là /dashboard: đổi tên web và sửa các đường dẫn trong tài liệu hướng dẫn chạy.
Rename-Item (Join-Path $Dst 'web') 'dashboard'
$utf8 = New-Object System.Text.UTF8Encoding($false)
foreach ($md in 'README.md', 'dashboard\README.md', 'server\README.md', 'agent\README.md', 'docs\ket-qua-test\README.md') {
    $f = Join-Path $Dst $md
    $t = [IO.File]::ReadAllText($f, $utf8)
    $t = $t -replace '\bcd web\b', 'cd dashboard' -replace '(?<=[`(/])web/', 'dashboard/'
    $t = $t.Replace('Chính là `/dashboard` của đề. ', '')
    [IO.File]::WriteAllText($f, $t, $utf8)
}

# 2. /tests: ảnh chụp và nhật ký chạy test (test thật nằm cạnh từng phần: web/src, server/tests, agent/tests).
Copy-Item (Join-Path $Dst 'docs\ket-qua-test') (Join-Path $Dst 'tests') -Recurse

# 3. /demo/video.mp4 (video không nằm trong Git vì nặng).
New-Item -ItemType Directory (Join-Path $Dst 'demo') | Out-Null
if (-not $Video) { $Video = Join-Path $repo 'demo\video.mp4' }
$coVideo = Test-Path $Video
if ($coVideo) { Copy-Item $Video (Join-Path $Dst 'demo\video.mp4') }

# 4. Nén lại để nộp.
$nen = "$Dst.zip"
if (Test-Path $nen) { Remove-Item $nen -Force }
# Không dùng Compress-Archive: bản PowerShell 5.1 ghi đường dẫn bằng dấu \, giải nén trên macOS hay Linux ra tên tệp hỏng.
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($Dst, $nen, [IO.Compression.CompressionLevel]::Optimal, $false)

# 5. Liệt kê những chỗ còn trống.
$mau = '\[(Họ và tên[^\]]*|Họ tên giảng viên|MSSV|Tên hoặc số nhóm|nhóm xác nhận|nhóm điền|Dán link YouTube|email liên hệ[^\]]*|Thành viên \d|điền|thầy/cô …|Chèn logo[^\]]*)\]'
$thieu = @()
if (-not $coVideo) { $thieu += "demo\video.mp4: chưa có video (truyền -Video <đường dẫn> hoặc đặt ở $repo\demo\video.mp4)" }
foreach ($md in 'docs\PRIVACY.md', 'docs\AI_USAGE.md') {
    $n = (Select-String -Path (Join-Path $Dst $md) -Pattern $mau -AllMatches | ForEach-Object { $_.Matches.Count } | Measure-Object -Sum).Sum
    if ($n) { $thieu += "${md}: còn $n chỗ trống" }
}
foreach ($docx in 'docs\BaoCao.docx', 'docs\ky-thuat-mang\BaoCaoKyThuatMang.docx') {
    $z = [IO.Compression.ZipFile]::OpenRead((Join-Path $Dst $docx))
    $r = New-Object IO.StreamReader($z.GetEntry('word/document.xml').Open())
    $chu = $r.ReadToEnd() -replace '<[^>]+>', ''
    $r.Close(); $z.Dispose()
    $n = ([regex]::Matches($chu, $mau)).Count
    if ($n) { $thieu += "${docx}: còn $n chỗ trống (tên, MSSV, giảng viên, nhóm, logo)" }
}

Write-Host ''
Write-Host "Đã dựng: $Dst" -ForegroundColor Green
Write-Host "Tệp nén: $nen ($([math]::Round((Get-Item $nen).Length / 1MB, 1)) MB)" -ForegroundColor Green
if ($thieu) {
    Write-Host 'Còn phải điền trước khi nộp:' -ForegroundColor Yellow
    $thieu | ForEach-Object { Write-Host "  - $_" -ForegroundColor Yellow }
    Write-Host 'Sửa trong kho, commit, rồi chạy lại script với -Force. Nhớ xuất lại BaoCaoKyThuatMang.pdf sau khi sửa bản Word.' -ForegroundColor Yellow
} else {
    Write-Host 'Không còn chỗ trống nào script nhận ra.' -ForegroundColor Green
}
