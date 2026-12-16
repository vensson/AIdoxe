# Tài liệu REST API — SmartParking AI

Base URL: `http://127.0.0.1:8000`  
Tài liệu tương tác OpenAPI (Swagger UI): `http://127.0.0.1:8000/docs`

## Nhóm API chính

| Nhóm | Endpoint tiêu biểu | Mô tả |
| :--- | :--- | :--- |
| Health | `GET /api/health` | Kiểm tra kết nối SQLite và trạng thái file mô hình AI |
| Auth | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`, `PUT /api/auth/profile`, `POST /api/auth/change-password` | Xác thực JWT + Cookie, quản lý phiên và hồ sơ |
| Users (RBAC) | `GET/POST /api/users`, `PUT /api/users/{id}`, `GET /api/users/{id}/activity` | Quản lý nhân viên (ADMIN/MANAGER) |
| Parking | `GET/POST/PUT /api/parking/lots`, `/zones`, `/spots`, `GET /api/parking/map`, `GET /api/parking/spots/available` | Quản lý bãi, khu, vị trí đỗ và sơ đồ |
| Vehicles | `GET/POST /api/vehicles`, `PUT /api/vehicles/{id}`, `GET /api/vehicles/check/{plate}`, `GET /api/vehicles/{id}/history` | Quản lý danh bạ phương tiện |
| Sessions | `POST /api/sessions/entry`, `POST /api/sessions/exit/preview`, `POST /api/sessions/exit/confirm`, `GET /api/sessions`, `GET /api/sessions/export/csv` | Quy trình xe vào, tính phí xe ra, lịch sử & xuất CSV |
| Pricing | `GET/POST/PUT /api/pricing`, `GET /api/pricing/simulate` | Cấu hình bảng giá & công cụ tính thử |
| Payments | `GET/POST /api/payments`, `GET /api/payments/{id}` | Quản lý thanh toán thủ công & biên nhận |
| AI & Cameras | `GET /api/recognition/status`, `POST /api/recognition/image`, `POST /api/recognition/webcam/{id}`, `POST /api/recognition/confirm`, `GET /api/recognition/history`, `GET/POST/PUT /api/cameras` | Nhận diện biển số AI PTMLe2 & quản lý camera |
| Dashboard & Reports | `GET /api/dashboard/summary`, `GET /api/dashboard/charts`, `GET /api/reports/overview`, `GET /api/reports/export` | Số liệu thống kê thực tế & xuất báo cáo |
| System | `GET /api/audit-logs`, `GET/PUT /api/settings` | Nhật ký hệ thống & cài đặt vận hành |

