# SmartParking AI - Khởi động Frontend React Vite (http://localhost:5173)
$root = "D:\SmartParkingSystem"
$env:TEMP = "$root\.temp"
$env:TMP = "$root\.temp"
$env:npm_config_cache = "$root\.cache\npm"

Write-Host "Đang khởi động SmartParking AI Frontend tại http://localhost:5173 ..." -ForegroundColor Cyan
Set-Location "$root\frontend"
npm run dev

