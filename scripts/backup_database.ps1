# SmartParking AI - Sao lưu SQLite Database an toàn bằng SQLite Online Backup API
$root = "D:\SmartParkingSystem"
$src = "$root\data\parking.db"
$backupDir = "$root\data\backups"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

if (-not (Test-Path $src)) {
    Write-Host "[LỖI] Không tìm thấy file database tại $src" -ForegroundColor Red
    exit 1
}

$ts = Get-Date -Format "yyyyMMdd_HHmmss"
$dst = "$backupDir\parking_backup_$ts.db"

& "$root\backend\.venv\Scripts\python.exe" -c "import sqlite3; s=sqlite3.connect(r'$src'); d=sqlite3.connect(r'$dst'); s.backup(d); d.close(); s.close(); print('Backup OK:', r'$dst')"

