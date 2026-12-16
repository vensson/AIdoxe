# SmartParking AI - Cài đặt toàn bộ môi trường trên ổ D
$ErrorActionPreference = "Stop"
$root = "D:\SmartParkingSystem"

$env:TEMP = "$root\.temp"
$env:TMP = "$root\.temp"
$env:PIP_CACHE_DIR = "$root\.cache\pip"
$env:npm_config_cache = "$root\.cache\npm"

New-Item -ItemType Directory -Force -Path "$root\.temp", "$root\.cache\pip", "$root\.cache\npm", "$root\data\backups", "$root\data\logs", "$root\data\uploads" | Out-Null

Write-Host "=== 1. CÀI ĐẶT BACKEND PYTHON (.venv) ===" -ForegroundColor Cyan
$venvPy = "$root\backend\.venv\Scripts\python.exe"
if (-not (Test-Path $venvPy)) {
    python -m venv "$root\backend\.venv"
}
& $venvPy -m pip install --upgrade pip --cache-dir "$root\.cache\pip"
& $venvPy -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu --cache-dir "$root\.cache\pip"
& $venvPy -m pip install -r "$root\backend\requirements.txt" --cache-dir "$root\.cache\pip"

Write-Host "`n=== 2. CHẠY ALEMBIC MIGRATION & SEED DỮ LIỆU LÕI ===" -ForegroundColor Cyan
Push-Location "$root\backend"
& "$root\backend\.venv\Scripts\alembic.exe" upgrade head
& $venvPy -m app.db.seed
Pop-Location

Write-Host "`n=== 3. CÀI ĐẶT FRONTEND (npm) ===" -ForegroundColor Cyan
Push-Location "$root\frontend"
npm install --cache "$root\.cache\npm"
Pop-Location

Write-Host "`n[HOÀN TẤT] Đã cài đặt xong SmartParking AI!" -ForegroundColor Green

