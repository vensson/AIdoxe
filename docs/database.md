# Thiết kế Cơ sở dữ liệu SQLite

File cơ sở dữ liệu: `D:\SmartParkingSystem\data\parking.db`  
Quản lý schema: **SQLAlchemy 2.0 ORM** (`backend/app/models/entities.py`) + **Alembic Migrations** (`backend/alembic/versions/20261124_0001_initial_schema.py`).

## Danh sách 12 bảng chính

1. `users`: Tài khoản nhân sự (`ADMIN`, `MANAGER`, `STAFF`), mật khẩu băm `bcrypt`, trạng thái kích hoạt.
2. `parking_lots`: Danh sách bãi đỗ xe, sức chứa tổng.
3. `parking_zones`: Khu vực đỗ xe theo tầng/loại xe (`MOTORBIKE`, `CAR`, `MIXED`), ràng buộc unique `(lot_id, code)`.
4. `parking_spots`: Từng vị trí đỗ (`AVAILABLE`, `OCCUPIED`, `RESERVED`, `MAINTENANCE`), tọa độ lưới `(row_index, col_index)`.
5. `vehicles`: Danh bạ phương tiện, cột `normalized_plate` duy nhất (unique) chống trùng lặp biển số.
6. `parking_sessions`: Phiên gửi xe từ lúc vào đến lúc ra, ảnh bằng chứng, snapshot bảng giá (`pricing_snapshot_json`), phí gốc/giảm giá/thực thu.
   - **Partial Unique Index `uq_active_session_plate`**: Đảm bảo mỗi biển số chỉ có tối đa 1 phiên `ACTIVE` tại một thời điểm.
   - **Partial Unique Index `uq_active_session_spot`**: Đảm bảo mỗi vị trí đỗ chỉ có tối đa 1 phiên `ACTIVE`.
7. `pricing_rules`: Quy tắc tính giá theo loại xe và chế độ (`HOURLY`, `PER_TURN`, `DAILY`, `OVERNIGHT`).
8. `payments`: Lịch sử thanh toán (`CASH`, `BANK_TRANSFER`, `WAIVED`), mã biên nhận duy nhất `receipt_code`.
9. `cameras`: Cấu hình camera (Webcam / RTSP), vai trò cổng (`ENTRY`, `EXIT`, `BOTH`).
10. `recognition_logs`: Lịch sử suy luận AI OCR, độ tin cậy, bounding box, ảnh toàn cảnh/crop, lịch sử sửa biển số.
11. `audit_logs`: Nhật ký hệ thống ghi lại mọi thao tác quan trọng và lỗi AI.
12. `system_settings`: Các tham số cấu hình vận hành và ngưỡng AI.

## Chạy Migration

```powershell
cd D:\SmartParkingSystem\backend
.\.venv\Scripts\alembic.exe upgrade head
```

