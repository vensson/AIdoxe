# SmartParking AI - Nạp dữ liệu mẫu (không ghi đè dữ liệu thật)
$root = "D:\SmartParkingSystem"
Set-Location "$root\backend"
& "$root\backend\.venv\Scripts\alembic.exe" upgrade head
& "$root\backend\.venv\Scripts\python.exe" -m app.db.seed --demo
Write-Host "Hoàn tất nạp dữ liệu mẫu!" -ForegroundColor Green

