from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="STAFF", index=True)  # ADMIN, MANAGER, STAFF
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    zones = relationship("ParkingZone", back_populates="lot", cascade="all, delete-orphan")


class ParkingZone(Base):
    __tablename__ = "parking_zones"
    __table_args__ = (UniqueConstraint("lot_id", "code", name="uq_zone_lot_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lot_id: Mapped[int] = mapped_column(Integer, ForeignKey("parking_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, default="MIXED")  # MOTORBIKE, CAR, MIXED
    capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    floor: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, default="Tầng 1")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    lot = relationship("ParkingLot", back_populates="zones")
    spots = relationship("ParkingSpot", back_populates="zone", cascade="all, delete-orphan")


class ParkingSpot(Base):
    __tablename__ = "parking_spots"
    __table_args__ = (UniqueConstraint("zone_id", "spot_code", name="uq_spot_zone_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    zone_id: Mapped[int] = mapped_column(Integer, ForeignKey("parking_zones.id", ondelete="CASCADE"), nullable=False, index=True)
    spot_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, default="MOTORBIKE", index=True)  # MOTORBIKE, CAR
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="AVAILABLE", index=True)  # AVAILABLE, OCCUPIED, RESERVED, MAINTENANCE
    row_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    col_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    zone = relationship("ParkingZone", back_populates="spots")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plate_number: Mapped[str] = mapped_column(String(30), nullable=False)
    normalized_plate: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, default="MOTORBIKE", index=True)  # MOTORBIKE, CAR
    owner_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    owner_phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    color: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE", index=True)  # ACTIVE, VIP, BLACKLISTED
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    sessions = relationship("ParkingSession", back_populates="vehicle")


class PricingRule(Base):
    __tablename__ = "pricing_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # MOTORBIKE, CAR
    pricing_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="HOURLY")  # HOURLY, PER_TURN, DAILY, OVERNIGHT
    base_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    hourly_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    first_hours_included: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    overnight_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    daily_price: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    max_daily_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    rounding_rule: Mapped[str] = mapped_column(String(20), nullable=False, default="CEIL_HOUR")  # CEIL_HOUR, CEIL_30MIN, EXACT_MINUTE
    grace_period_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    camera_type: Mapped[str] = mapped_column(String(20), nullable=False, default="WEBCAM")  # WEBCAM, RTSP, SIMULATION
    gate_role: Mapped[str] = mapped_column(String(20), nullable=False, default="ENTRY")  # ENTRY, EXIT, BOTH
    source_uri: Mapped[str] = mapped_column(String(255), nullable=False, default="0")
    lot_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("parking_lots.id", ondelete="SET NULL"), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="OFFLINE")  # ONLINE, OFFLINE, ERROR
    last_recognition_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class ParkingSession(Base):
    __tablename__ = "parking_sessions"
    __table_args__ = (
        Index(
            "uq_active_session_plate",
            "normalized_plate",
            unique=True,
            sqlite_where=text("status = 'ACTIVE'"),
        ),
        Index(
            "uq_active_session_spot",
            "spot_id",
            unique=True,
            sqlite_where=text("status = 'ACTIVE' AND spot_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    vehicle_id: Mapped[int] = mapped_column(Integer, ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False, index=True)
    plate_number: Mapped[str] = mapped_column(String(30), nullable=False)
    normalized_plate: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # MOTORBIKE, CAR
    spot_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("parking_spots.id", ondelete="SET NULL"), nullable=True, index=True)

    entry_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    exit_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    duration_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE", index=True)  # ACTIVE, COMPLETED, CANCELLED, ABNORMAL

    entry_image_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    exit_image_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    entry_plate_crop_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    exit_plate_crop_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    entry_camera_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True)
    exit_camera_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True)
    entry_staff_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    exit_staff_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    pricing_rule_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("pricing_rules.id", ondelete="SET NULL"), nullable=True)
    pricing_snapshot_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    calculated_fee: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    discount_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    final_fee: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    payment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="UNPAID", index=True)  # UNPAID, PAID, WAIVED

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    vehicle = relationship("Vehicle", back_populates="sessions")
    spot = relationship("ParkingSpot")
    entry_staff = relationship("User", foreign_keys=[entry_staff_id])
    exit_staff = relationship("User", foreign_keys=[exit_staff_id])
    payments = relationship("Payment", back_populates="session", cascade="all, delete-orphan")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    receipt_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    session_id: Mapped[int] = mapped_column(Integer, ForeignKey("parking_sessions.id", ondelete="RESTRICT"), nullable=False, index=True)
    amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    discount_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    net_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False, default="CASH")  # CASH, BANK_TRANSFER, WAIVED
    payment_status: Mapped[str] = mapped_column(String(20), nullable=False, default="PAID", index=True)  # UNPAID, PAID, REFUNDED
    reference_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    processed_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    is_demo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    session = relationship("ParkingSession", back_populates="payments")
    staff = relationship("User", foreign_keys=[processed_by])


class RecognitionLog(Base):
    __tablename__ = "recognition_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    camera_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("cameras.id", ondelete="SET NULL"), nullable=True, index=True)
    mode: Mapped[str] = mapped_column(String(20), nullable=False, default="UPLOAD", index=True)  # WEBCAM, UPLOAD, SIMULATION
    raw_plate: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    normalized_plate: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, index=True)
    ocr_mode: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # ONE_LINE, TWO_LINE, NONE
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    bbox_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    full_image_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    crop_image_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="SUCCESS", index=True)  # SUCCESS, LOW_CONFIDENCE, NO_PLATE, ERROR
    was_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    corrected_plate: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    confirmed_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    session_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("parking_sessions.id", ondelete="SET NULL"), nullable=True)
    processing_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    details_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    value_type: Mapped[str] = mapped_column(String(20), nullable=False, default="STRING")  # STRING, FLOAT, INT, BOOL, JSON
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="GENERAL", index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_by: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

