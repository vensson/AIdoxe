# Hướng dẫn Triển khai, Vận hành & Sao lưu

## 1. Cấu trúc triển khai trên ổ D
Toàn bộ hệ thống lưu tại `D:\SmartParkingSystem`:
- `backend\.venv`: Môi trường Python 3.11 độc lập.
- `frontend\node_modules` & `frontend\dist`: Thư viện và bản build React.
- `data\parking.db`: Cơ sở dữ liệu SQLite (chế độ WAL).
- `data\uploads\`: Ảnh bằng chứng nhận diện / xe vào / xe ra.
- `data\backups\`: Các bản sao lưu SQLite.
- `data\logs\smartparking.log`: File log xoay vòng (5 MB x 5 file).

## 2. Cấu hình bảo mật trước khi đưa vào vận hành thực tế
1. Mở `D:\SmartParkingSystem\backend\.env` và đổi `SECRET_KEY` thành chuỗi ngẫu nhiên dài tối thiểu 32 ký tự.
2. Đăng nhập bằng `admin` và đổi mật khẩu mặc định cho tất cả tài khoản (`admin`, `manager`, `staff`).
3. Không commit file `.env` hoặc file `data/parking.db` lên Git công khai (đã cấu hình trong `.gitignore`).

## 3. Sao lưu và Khôi phục SQLite

### Sao lưu an toàn (Online Backup API — không làm hỏng DB đang chạy)
```powershell
cd D:\SmartParkingSystem
powershell -ExecutionPolicy Bypass -File .\scripts\backup_database.ps1
```
File sao lưu được lưu tại `D:\SmartParkingSystem\data\backups\parking_backup_YYYYMMDD_HHMMSS.db`.

### Khôi phục từ bản sao lưu
1. Dừng Backend trước khi khôi phục.
2. Chạy lệnh:
```powershell
cd D:\SmartParkingSystem
powershell -ExecutionPolicy Bypass -File .\scripts\restore_database.ps1 -BackupFile "D:\SmartParkingSystem\data\backups\parking_backup_YYYYMMDD_HHMMSS.db"
```
Script tự động sao lưu bản dự phòng `pre_restore_*.db` trước khi ghi đè.

