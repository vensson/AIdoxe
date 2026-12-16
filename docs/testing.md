# Tài liệu Kiểm thử Tự động

## 1. Bộ kiểm thử Backend & AI (`pytest`)

Chạy toàn bộ bộ kiểm thử bằng lệnh:
```powershell
cd D:\SmartParkingSystem\backend
.\.venv\Scripts\python.exe -m pytest -v
```

Các kịch bản kiểm thử gồm:
- `tests/test_api_e2e.py` (chạy trên SQLite tạm trong `D:\SmartParkingSystem\.temp`, không ảnh hưởng DB thật):
  - `test_health_check`: Kiểm tra `/api/health`, kết nối DB và hiện diện file model AI.
  - `test_auth_and_rbac`: Đăng nhập sai bị từ chối (401), chưa đăng nhập bị chặn (401), `STAFF` bị chặn quyền quản trị (403), `ADMIN` truy cập thành công (200).
  - `test_vehicles_crud_and_duplicate_check`: Tạo, sửa phương tiện, chặn biển số trùng chuẩn hóa (409).
  - `test_pricing_calculation_logic`: Kiểm tra miễn phí đầu (grace period), tính phí theo giờ, làm tròn và giảm giá.
  - `test_full_e2e_entry_exit_payment_dashboard`: Quy trình đầy đủ Đăng nhập → Xe vào → Chặn phiên trùng (409) → Chặn trùng vị trí (409) → Tính phí xe ra → Xác nhận thanh toán → Chặn xuất xe 2 lần (409) → Chặn thanh toán trùng (409) → Kiểm tra Dashboard, Báo cáo và Xuất CSV.
- `tests/test_ai_recognition.py`:
  - `test_model_files_present_and_loadable`: Nạp thật YOLO11n + PaddleOCR V2.
  - `test_invalid_image_bytes`: Xử lý an toàn ảnh hỏng (`status=ERROR`).
  - `test_blank_image_no_plate`: Xử lý ảnh không có biển số (`status=NO_PLATE`).
  - `test_ocr_one_line_and_two_line_pipeline`: Kiểm tra nhánh OCR 1 dòng và 2 dòng.
  - `test_real_plate_image_if_available`: Kiểm tra suy luận trên ảnh mẫu thật.

## 2. Kiểm thử Build Frontend

```powershell
cd D:\SmartParkingSystem\frontend
npm run build
```
Kiểm tra TypeScript (`tsc -b`) và đóng gói production bundle bằng Vite (`dist/`).

