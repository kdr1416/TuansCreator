# Installs on a staff computer, or updates the copy already there. Started by Cai-dat.cmd; run it again after an
# interruption and it goes on from the unfinished step. Saved with a BOM: Windows PowerShell needs it for Vietnamese.
param([string]$Folder, [string]$Name, [switch]$Yes, [switch]$NoIcon)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$package = Split-Path $PSScriptRoot -Parent
$python = $null

function Say($text) { Write-Host "`n$text" -ForegroundColor Cyan }
function Agree($question) { if (-not $Yes -and (Read-Host "$question (Enter = đồng ý, K = dừng)") -match '^\s*k') { throw 'Bạn đã chọn dừng.' } }
function Run($what, [scriptblock]$command) {
  & $command | Out-Host
  if ($LASTEXITCODE) { throw "$what chưa xong. Thường là do mạng: kiểm tra mạng." }
}
function Step($id, $title, [scriptblock]$command) {
  $marks = Join-Path $Folder 'local\cai-dat.txt'
  if ((Test-Path -LiteralPath $marks) -and ((Get-Content -LiteralPath $marks -Encoding UTF8) -contains $id)) { return }
  Say $title
  & $command
  Add-Content -LiteralPath $marks -Value $id -Encoding UTF8
}
function Hash($file) { (Get-FileHash -LiteralPath (Join-Path $package $file)).Hash.Substring(0, 12) }
function Fresh-Path { $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User') }

function Is-312($exe) {  # the python.exe in WindowsApps only opens the Store
  if (-not $exe -or $exe -like '*\WindowsApps\*' -or -not (Test-Path -LiteralPath $exe)) { return $false }
  (& $exe -c "import sys; print(sys.version_info[:2] == (3, 12) and sys.maxsize > 2**32)") -eq 'True'
}
function Find-Python {
  $known = @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object Source)
  foreach ($key in 'HKCU:', 'HKLM:') {
    $at = Get-ItemProperty "$key\Software\Python\PythonCore\3.12\InstallPath" -ErrorAction SilentlyContinue
    if ($at) { $known += Join-Path $at.'(default)' 'python.exe' }
  }
  $known | Where-Object { Is-312 $_ } | Select-Object -First 1
}
function First-Python { Get-Command python.exe -All -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source }
function Put-First($exe) {  # Claude types "python": this must be the one that answers
  $home312 = Split-Path $exe -Parent
  $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
  $old = $key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
  $key.SetValue('Path', "$home312;$home312\Scripts;$old", 'ExpandString')
  $key.Close()
  [Environment]::SetEnvironmentVariable('VIDEO_CUA_TOI', $null, 'User')  # tells Windows the Path changed
  Fresh-Path
}
function Node-Ok { (Get-Command node.exe -ErrorAction SilentlyContinue) -and [int]((& node.exe -v) -replace '^v(\d+).*', '$1') -ge 20 }
function Chrome-Ok { [bool]($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA | Where-Object { $_ -and (Test-Path "$_\Google\Chrome\Application\chrome.exe") }) }

function Choose-Folder {
  $best = [IO.DriveInfo]::GetDrives() | Where-Object { $_.DriveType -eq 'Fixed' -and $_.IsReady } | Sort-Object AvailableFreeSpace -Descending | Select-Object -First 1
  $usual = if ($best.Name -eq "$env:SystemDrive\") { "$HOME\Video-cua-toi" } else { "$($best.Name)Video-cua-toi" }
  $typed = if ($Folder) { $Folder } else { Read-Host "Cài vào thư mục nào? (Enter = $usual)" }
  $typed = $typed.Trim().Trim('"')
  if (-not $typed) { $typed = $usual }
  if ($typed -notmatch '^[A-Za-z]:\\.') { throw 'Địa chỉ thư mục phải đủ cả ổ đĩa, ví dụ E:\Video-cua-toi.' }
  $typed = [IO.Path]::GetFullPath($typed).TrimEnd('\')
  if ($typed.Length -gt 90) { throw 'Địa chỉ thư mục dài quá, chọn chỗ ngắn hơn.' }
  foreach ($cloud in $env:OneDrive, $env:OneDriveCommercial, $env:OneDriveConsumer) {
    if ($cloud -and "$typed\".StartsWith("$cloud\", 'OrdinalIgnoreCase')) { throw 'Thư mục này tự đẩy lên OneDrive, video bệnh nhân sẽ lên mạng theo. Chọn chỗ khác.' }
  }
  if ("$typed\".StartsWith("$package\", 'OrdinalIgnoreCase')) { throw 'Chọn chỗ khác, không phải trong thư mục bộ cài vừa giải nén.' }
  $typed
}

function Check-Computer([bool]$first) {  # the same limits as the page's machine check
  $limits = [regex]::Match([IO.File]::ReadAllText("$package\tools\machine.py"), 'RAM_MIN, DISK_MIN, SLACK = (\d+), (\d+), (\d+)').Groups
  $ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 1)
  $free = [math]::Round([IO.DriveInfo]::new([IO.Path]::GetPathRoot($Folder)).AvailableFreeSpace / 1GB, 1)
  $cards = @(Get-CimInstance Win32_VideoController | ForEach-Object Name)
  Say "Máy này: RAM $ram GB, ổ $([IO.Path]::GetPathRoot($Folder)) còn $free GB, card $($cards -join ' + ')"
  if ($ram + [int]$limits[3].Value -lt [int]$limits[1].Value) { throw "Máy không đủ: RAM $ram GB, cần từ $($limits[1].Value) GB. Chưa tải gì." }
  if ($first -and $free -lt [int]$limits[2].Value) { throw "Ổ này không đủ chỗ: còn $free GB, cần từ $($limits[2].Value) GB. Dọn bớt hoặc chọn ổ khác. Chưa tải gì." }
  [bool]($cards -match 'NVIDIA')
}

function Install-Programs {
  $wanted = @(
    @{ Name = 'Git'; Id = 'Git.Git'; Ok = { Get-Command git.exe -ErrorAction SilentlyContinue }; More = @() },
    @{ Name = 'Python 3.12'; Id = 'Python.Python.3.12'; Ok = { Find-Python }; More = @('--override', '/quiet InstallAllUsers=0 PrependPath=1') },
    @{ Name = 'Node.js'; Id = 'OpenJS.NodeJS.LTS'; Ok = { Node-Ok }; More = @() },
    @{ Name = 'FFmpeg'; Id = 'Gyan.FFmpeg'; Ok = { Get-Command ffmpeg.exe -ErrorAction SilentlyContinue }; More = @() },
    @{ Name = 'Google Chrome'; Id = 'Google.Chrome'; Ok = { Chrome-Ok }; More = @() })
  $missing = @($wanted | Where-Object { -not (& $_.Ok) })
  if ($missing) {
    Say "Cần cài thêm: $(($missing | ForEach-Object { $_.Name }) -join ', '). Windows sẽ hỏi quyền."
    Agree 'Tiếp tục là đồng ý điều khoản sử dụng của các phần mềm này.'
    if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) { throw 'Máy thiếu công cụ cài của Windows. Mở Microsoft Store, cài "App Installer".' }
  }
  foreach ($one in $missing) {
    Say "Đang cài $($one.Name)..."
    $more = $one.More
    & winget.exe install --id $one.Id -e --source winget --accept-package-agreements --accept-source-agreements @more | Out-Host
    Fresh-Path
    if (-not (& $one.Ok)) { throw "Chưa cài được $($one.Name)." }
  }
  $found = Find-Python
  if ((First-Python) -ne $found) { Put-First $found }
  if (-not (Is-312 (First-Python))) { throw "Máy có một Python khác đứng trước ($(First-Python)). Nhờ người hỗ trợ gỡ bản đó." }
  $found
}

function Stop-OldPage {  # a page left open would keep running the old code
  foreach ($port in 8770..8779) {
    $line = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $line) { continue }
    try { $page = Invoke-RestMethod "http://127.0.0.1:$port/ping" -TimeoutSec 3 } catch { continue }
    if ($page.root -eq $Folder) { Stop-Process -Id $line.OwningProcess -Force }
  }
}

function Make-Icon($desktop = [Environment]::GetFolderPath('Desktop')) {
  $plain = Join-Path $env:TEMP 'video-cua-toi.lnk'  # WScript.Shell makes the file but only takes plain letters; Shell.Application takes all
  $empty = (New-Object -ComObject WScript.Shell).CreateShortcut($plain)
  $empty.TargetPath = "$env:SystemRoot\System32\cmd.exe"
  $empty.Save()
  Move-Item -LiteralPath $plain (Join-Path $desktop 'Video của tôi.lnk') -Force
  $icon = (New-Object -ComObject Shell.Application).NameSpace($desktop).ParseName('Video của tôi.lnk').GetLink
  $icon.Path = "$Folder\Mo-trang.cmd"
  $icon.WorkingDirectory = $Folder
  $icon.SetIconLocation("$env:SystemRoot\System32\imageres.dll", 18)
  $icon.Save()
}

try {
  Write-Host 'Bộ cài "Video của tôi"' -ForegroundColor Green
  if (-not (Test-Path -LiteralPath "$package\manifest.json")) { throw 'Bộ cài thiếu file. Giải nén lại cả file zip.' }
  $new = (Get-Content -LiteralPath "$package\manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json).version
  $Folder = Choose-Folder
  $old = if (Test-Path -LiteralPath "$Folder\manifest.json") { (Get-Content -LiteralPath "$Folder\manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json).version }
  $begun = Test-Path -LiteralPath "$Folder\local\cai-dat.txt"
  if (-not $old -and -not $begun -and (Test-Path -LiteralPath $Folder) -and (Get-ChildItem -LiteralPath $Folder -Force | Select-Object -First 1)) { throw "Thư mục $Folder đang có thứ khác. Chọn một thư mục trống hoặc chưa có." }
  $nvidia = Check-Computer (-not $begun)
  if ($begun -and $old -ne $new -and $old) {
    Say "Thư mục này đang có bản $old. Bản mới là $new. Video, quy tắc, thư viện và cấu hình của bạn giữ nguyên."
    Agree 'Đóng trang và ứng dụng Claude trước, rồi cập nhật?'
  }
  if (-not $begun) {
    if (-not $Name) { $Name = Read-Host 'Tên của bạn (ghi vào nhật ký khi xuất video)' }
    New-Item -ItemType Directory -Force "$Folder\local", "$Folder\episodes" | Out-Null
    @{ user = $Name.Trim() } | ConvertTo-Json | Set-Content -LiteralPath "$Folder\local\machine.json" -Encoding UTF8
    New-Item -ItemType File "$Folder\local\cai-dat.txt" | Out-Null
  }

  $python = Install-Programs
  Say 'Chép chương trình...'  # every time: it changes nothing when this version is already in place
  Stop-OldPage
  Set-Location -LiteralPath $package
  & $python -B -m install.update $Folder | Out-Host
  if ($LASTEXITCODE) { throw 'Chưa chép được chương trình.' }
  Set-Location -LiteralPath $Folder
  Step "python $(Hash 'install\requirements.txt')" 'Tải phần dựng...' { Run 'Tải phần dựng' { & $python -m pip install --disable-pip-version-check -r install\requirements.txt } }
  Step "nghe $(Hash 'install\requirements-voice.txt') $nvidia" 'Tải phần nghe lời nói (vài GB, lâu nhất)...' {
    Run 'Chuẩn bị phần nghe' { & $python -m venv .venv }
    $where = if ($nvidia) { @('--extra-index-url', 'https://download.pytorch.org/whl/cu128') } else { @() }
    Run 'Tải phần nghe' { & .venv\Scripts\python.exe -m pip install --disable-pip-version-check -r install\requirements-voice.txt @where }
  }
  Step "npm $(Hash 'package-lock.json')" 'Tải phần chuyển động...' { Run 'Tải phần chuyển động' { & npm.cmd ci --no-audit --no-fund } }
  Step "remotion $(Hash 'engines\remotion\package-lock.json')" 'Tải phần dựng video quay...' { Run 'Tải phần dựng video quay' { & npm.cmd ci --no-audit --no-fund --prefix engines\remotion } }

  Say 'Kiểm lần cuối...'
  Run 'Đo máy' { & $python -B -m tools.machine --write }
  Run 'Kiểm chương trình và phông chữ' { & $python -B -c "from videocreator_harness import settings; from pathlib import Path; from tools import frame_kit, edit; font = Path(settings.caption_font()['file']); print('Phông phụ đề:', font.name if font.is_file() else 1 / 0)" }
  Run 'Kiểm FFmpeg' { & ffmpeg.exe -hide_banner -version | Out-Null }
  if (-not $NoIcon) { Make-Icon }
  Say "Xong bản $new, ở $Folder."
  Write-Host 'Bấm biểu tượng "Video của tôi" trên màn hình để mở trang. Đọc tiếp HUONG-DAN.md trong thư mục đó.'
} catch {
  Write-Host "`nChưa xong: $($_.Exception.Message)" -ForegroundColor Yellow
  Write-Host 'Xử lý xong thì bấm lại Cai-dat, nó làm tiếp từ bước đang dở. Vẫn không được thì chụp màn hình này gửi người hỗ trợ.'
  exit 1
}
