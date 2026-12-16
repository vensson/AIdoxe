# SmartParking AI - Khởi động Backend FastAPI (http://127.0.0.1:8000)
$root = "D:\SmartParkingSystem"
$env:TEMP = "$root\.temp"
$env:TMP = "$root\.temp"
$env:YOLO_CONFIG_DIR = "$root\.cache\ultralytics"
$env:PADDLE_HOME = "$root\.cache\paddle"

Write-Host "Đang khởi động SmartParking AI Backend tại http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Write-Host "Tài liệu API Swagger: http://127.0.0.1:8000/docs" -ForegroundColor Green

Set-Location "$root\backend"
& "$root\backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000

