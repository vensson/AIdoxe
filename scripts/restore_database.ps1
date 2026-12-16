# SmartParking AI - Khôi phục SQLite Database từ bản sao lưu
param(
    [Parameter(Mandatory=$true)]
    [string]$BackupFile
)
$root = "D:\SmartParkingSystem"
$target = "$root\data\parking.db"

if (-not (Test-Path $BackupFile)) {
    Write-Host "[LỖI] Không tìm thấy file backup: $BackupFile" -ForegroundColor Red
    exit 1
}

# Tạo bản sao an toàn trước khi khôi phục
if (Test-Path $target) {
    $ts = Get-Date -Format "yyyyMMdd_HHmmss"
    $safety = "$root\data\backups\pre_restore_$ts.db"
    Copy-Item $target $safety -Force
    Write-Host "Đã tạo bản sao an toàn trước khi khôi phục: $safety" -ForegroundColor Yellow
}

Copy-Item $BackupFile $target -Force
Write-Host "[HOÀN TẤT] Đã khôi phục database từ $BackupFile" -ForegroundColor Green

