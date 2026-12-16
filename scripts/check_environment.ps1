# SmartParking AI - Kiểm tra môi trường
$ErrorActionPreference = "Continue"
$root = "D:\SmartParkingSystem"
$env:YOLO_CONFIG_DIR = "$root\.cache\ultralytics"
$env:PADDLE_HOME = "$root\.cache\paddle"

Write-Host "=== KIỂM TRA MÔI TRƯỜNG SMARTPARKING AI ===" -ForegroundColor Cyan

# 1. Ổ đĩa
Write-Host "`n[1] Dung lượng ổ đĩa:" -ForegroundColor Yellow
[System.IO.DriveInfo]::GetDrives() | Where-Object { $_.IsReady } | ForEach-Object {
    Write-Host ("  {0} Còn trống: {1:N2} GB / Tổng: {2:N2} GB" -f $_.Name, ($_.AvailableFreeSpace/1GB), ($_.TotalSize/1GB))
}

# 2. Python venv
Write-Host "`n[2] Python Virtual Environment:" -ForegroundColor Yellow
$venvPy = "$root\backend\.venv\Scripts\python.exe"
if (Test-Path $venvPy) {
    & $venvPy --version
    & $venvPy -c "import fastapi, sqlalchemy, alembic, cv2, numpy, ultralytics, paddle, paddleocr; print('  [PASS] Tất cả thư viện Backend + AI đã sẵn sàng. NumPy:', numpy.__version__)"
} else {
    Write-Host "  [FAIL] Chưa có venv tại $venvPy" -ForegroundColor Red
}

# 3. Node & npm
Write-Host "`n[3] Node.js & npm:" -ForegroundColor Yellow
node --version
npm --version
if (Test-Path "$root\frontend\node_modules") {
    Write-Host "  [PASS] frontend\node_modules đã được cài đặt." -ForegroundColor Green
} else {
    Write-Host "  [WARN] Chưa cài frontend\node_modules." -ForegroundColor Yellow
}

# 4. Models PTMLe2
Write-Host "`n[4] Mô hình AI PTMLe2:" -ForegroundColor Yellow
$requiredModels = @(
    "$root\models\detection\best.pt",
    "$root\models\ocr_2line\inference\inference.pdmodel",
    "$root\models\ocr_2line\inference\inference.pdiparams",
    "$root\models\ocr_2line\inference\dict_keys.txt"
)
foreach ($m in $requiredModels) {
    if (Test-Path $m) {
        $sizeMB = [math]::Round((Get-Item $m).Length / 1MB, 2)
        Write-Host "  [PASS] $m ($sizeMB MB)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] Thiếu file: $m" -ForegroundColor Red
    }
}

# 5. Database
Write-Host "`n[5] SQLite Database:" -ForegroundColor Yellow
$dbFile = "$root\data\parking.db"
if (Test-Path $dbFile) {
    $dbKB = [math]::Round((Get-Item $dbFile).Length / 1KB, 2)
    Write-Host "  [PASS] $dbFile ($dbKB KB)" -ForegroundColor Green
} else {
    Write-Host "  [WARN] Chưa khởi tạo database. Chạy alembic upgrade head." -ForegroundColor Yellow
}
