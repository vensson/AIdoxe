import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "SmartParking AI"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Security
    SECRET_KEY: str = "change-this-secret-key-in-env-file-minimum-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    COOKIE_NAME: str = "smartparking_access_token"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"

    # Paths (Default to Drive D)
    DATABASE_URL: str = "sqlite:///D:/SmartParkingSystem/data/parking.db"
    MODELS_DIR: str = "D:/SmartParkingSystem/models"
    UPLOAD_DIR: str = "D:/SmartParkingSystem/data/uploads"
    LOG_DIR: str = "D:/SmartParkingSystem/data/logs"
    BACKUP_DIR: str = "D:/SmartParkingSystem/data/backups"
    YOLO_CONFIG_DIR: str = "D:/SmartParkingSystem/.cache/ultralytics"
    PADDLE_HOME: str = "D:/SmartParkingSystem/.cache/paddle"

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # AI & Upload Limits
    MAX_UPLOAD_SIZE_MB: int = 10
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.80
    TIMEZONE: str = "Asia/Ho_Chi_Minh"

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    def ensure_directories(self) -> None:
        for path_str in [
            self.UPLOAD_DIR,
            str(Path(self.UPLOAD_DIR) / "entries"),
            str(Path(self.UPLOAD_DIR) / "exits"),
            str(Path(self.UPLOAD_DIR) / "recognitions"),
            self.LOG_DIR,
            self.BACKUP_DIR,
            self.YOLO_CONFIG_DIR,
            self.PADDLE_HOME,
        ]:
            Path(path_str).mkdir(parents=True, exist_ok=True)
        # Ensure Ultralytics & Paddle use Drive D caches
        os.environ.setdefault("YOLO_CONFIG_DIR", self.YOLO_CONFIG_DIR)
        os.environ.setdefault("PADDLE_HOME", self.PADDLE_HOME)


settings = Settings()
settings.ensure_directories()

