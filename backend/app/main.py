from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import (
    auth,
    dashboard,
    parking,
    payments,
    pricing,
    recognition,
    sessions,
    system,
    users,
    vehicles,
)
from app.core.config import settings
from app.core.logging_config import logger
from app.db.seed import seed_core_data
from app.db.session import SessionLocal


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.ensure_directories()
    # Đảm bảo dữ liệu lõi tồn tại (không ghi đè dữ liệu hiện có)
    db = SessionLocal()
    try:
        seed_core_data(db)
    except Exception as exc:
        logger.warning("Bỏ qua seed_core_data khi khởi động (chưa chạy migration?): %s", exc)
    finally:
        db.close()
    logger.info("SmartParking AI Backend đã khởi động thành công.")
    yield
    logger.info("SmartParking AI Backend đang dừng...")


app = FastAPI(
    title="SmartParking AI API",
    description="Hệ thống Giám sát và Quản lý Bãi đỗ xe Thông minh ứng dụng Thị giác Máy tính (YOLO11n + PaddleOCR V2)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Đã xảy ra lỗi hệ thống nội bộ. Vui lòng thử lại hoặc liên hệ quản trị viên."},
    )


# Mount static uploads directory
uploads_path = Path(settings.UPLOAD_DIR)
uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(uploads_path)), name="uploads")

# Register all API routers
app.include_router(system.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(parking.router)
app.include_router(vehicles.router)
app.include_router(sessions.router)
app.include_router(pricing.router)
app.include_router(payments.router)
app.include_router(recognition.router)
app.include_router(dashboard.router)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }

