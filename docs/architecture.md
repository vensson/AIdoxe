# Kiến trúc Hệ thống SmartParking AI

## 1. Kiến trúc tổng thể

```text
[Trình duyệt / React SPA (localhost:5173)]
        │  REST API (JSON / Multipart Upload) + JWT Auth
        ▼
[FastAPI Backend (127.0.0.1:8000)]
   ├── API Layer (app/api/routers/*) — Auth, Users, Parking, Vehicles, Sessions, Pricing, Payments, Recognition, Dashboard, System
   ├── Service Layer (app/services/*) — Pricing Engine, Plate Utils, Audit Logger
   ├── AI Recognition Service (app/ai/recognition_service.py) — Singleton YOLO11n + PaddleOCR V2 (chạy trong threadpool)
   └── Persistence Layer (SQLAlchemy 2.0 + Alembic)
        │
        ▼
[SQLite Database (D:\SmartParkingSystem\data\parking.db)]
   + File Storage (D:\SmartParkingSystem\data\uploads\, logs\, backups\)
   + AI Models (D:\SmartParkingSystem\models\detection\best.pt, ocr_2line\inference\)
```

## 2. Nguyên tắc thiết kế

1. **Tách lớp rõ ràng**: Router chỉ tiếp nhận request/validate schema/kiểm tra quyền; nghiệp vụ tính phí, chuẩn hóa biển số, nhận diện AI và ghi nhật ký nằm ở tầng service riêng biệt.
2. **An toàn đồng thời**:
   - SQLite bật `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=WAL`, `PRAGMA busy_timeout=5000`.
   - Partial unique index bảo vệ toàn vẹn dữ liệu ở tầng database (không thể có 2 phiên `ACTIVE` cùng biển số hoặc cùng vị trí đỗ).
   - AI inference chạy qua `run_in_threadpool` kết hợp `threading.Lock` nên không làm treo event loop của FastAPI.
3. **Bảo toàn dữ liệu ổ D**: Toàn bộ venv, node_modules, pip/npm cache, temp, model, database và uploads đều nằm trong `D:\SmartParkingSystem`.

