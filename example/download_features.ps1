# Drive 의 MyDrive/manufacturing/features 를 features/cache/ 로 내려받음 (장서연).
#
#   powershell -ExecutionPolicy Bypass -File example/download_features.ps1
#   powershell -ExecutionPolicy Bypass -File example/download_features.ps1 -Only dino        # 한 백본만
#   powershell -ExecutionPolicy Bypass -File example/download_features.ps1 -Category agri_01 # 한 카테고리만 (세 폴더 모두)
#
# rclone 을 씀. 끊겨도 다시 실행하면 이미 받은 파일(크기·시각이 같은 것)은 건너뜀.
# 처음 한 번은 브라우저가 열려 Google 로그인과 권한 허용을 직접 해야 함 (읽기 전용 권한만 요청).
# 다 받은 뒤 featcache.py status 로 빠진 파일이 없는지 확인함.

param(
    [string]$Remote = "gdrive",                         # rclone 에 등록할 이름
    [string]$Src = "manufacturing/features",            # MyDrive 아래 경로
    [string]$Only = "",                                 # resnet18 / dino / aux 중 하나만 받을 때
    [string]$Category = "",                             # 카테고리 하나만 받을 때
    [int]$Transfers = 4
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dst = Join-Path $Root "features\cache"

# 1) rclone 준비
if (-not (Get-Command rclone -ErrorAction SilentlyContinue)) {
    Write-Host "rclone 설치 (winget)"
    winget install --id Rclone.Rclone -e --accept-source-agreements --accept-package-agreements
    $env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Links"
    if (-not (Get-Command rclone -ErrorAction SilentlyContinue)) {
        $exe = Get-ChildItem "$env:LOCALAPPDATA\Microsoft\WinGet\Packages" -Recurse -Filter rclone.exe | Select-Object -First 1
        if (-not $exe) { throw "rclone 설치 위치를 찾지 못함. 새 PowerShell 창에서 다시 실행할 것" }
        $env:Path += ";$($exe.DirectoryName)"
    }
}

# 2) Google Drive 연결 (처음 한 번. 브라우저에서 로그인)
if (-not ((rclone listremotes) -contains "${Remote}:")) {
    Write-Host "Google Drive 연결: 브라우저에서 로그인하고 허용을 누를 것"
    rclone config create $Remote drive scope drive.readonly
}

# 3) 용량 확인
$size = rclone size "${Remote}:$Src" --json | ConvertFrom-Json
$needGB = [math]::Round($size.bytes / 1e9, 1)
$drive = Get-PSDrive -Name ((Resolve-Path $Root).Drive.Name)
$freeGB = [math]::Round($drive.Free / 1e9, 1)
Write-Host "Drive 쪽 $($size.count)개 파일, $needGB GB / 로컬 남은 용량 $freeGB GB (이미 받은 것은 건너뜀)"

# 4) 내려받기
New-Item -ItemType Directory -Force $Dst | Out-Null
$args_ = @("copy", "${Remote}:$Src", $Dst, "--transfers", $Transfers, "--checkers", "8",
           "--drive-chunk-size", "64M", "--progress", "--stats-one-line", "--filter", "- _tmp/**")
if ($Only -and $Category) { $args_ += @("--filter", "+ /$Only/$Category/**") }
elseif ($Only) { $args_ += @("--filter", "+ /$Only/**") }
elseif ($Category) { $args_ += @("--filter", "+ /*/$Category/**") }
if ($Only -or $Category) { $args_ += @("--filter", "- **") }
rclone @args_
if ($LASTEXITCODE -ne 0) { throw "rclone 이 실패함 (코드 $LASTEXITCODE). 다시 실행하면 이어서 받음" }

# 5) 빠진 파일 확인
Push-Location $Root
try { uv run python example/featcache.py status } finally { Pop-Location }
