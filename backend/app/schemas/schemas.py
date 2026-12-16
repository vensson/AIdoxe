from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


# --- Auth & User ---
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=50)
    password: str = Field(..., min_length=4, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=4)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: Optional[str] = Field(None, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field("STAFF")
    phone: Optional[str] = Field(None, max_length=30)

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        val = v.upper()
        if val not in {"ADMIN", "MANAGER", "STAFF"}:
            raise ValueError("Vai trò phải là ADMIN, MANAGER hoặc STAFF.")
        return val


class UserUpdate(BaseModel):
    email: Optional[str] = Field(None, max_length=120)
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    role: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=30)
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=6, max_length=128)

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        val = v.upper()
        if val not in {"ADMIN", "MANAGER", "STAFF"}:
            raise ValueError("Vai trò phải là ADMIN, MANAGER hoặc STAFF.")
        return val


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    email: Optional[str] = Field(None, max_length=120)
    phone: Optional[str] = Field(None, max_length=30)


class UserOut(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    full_name: str
    role: str
    phone: Optional[str] = None
    is_active: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Parking Lot / Zone / Spot ---
class ParkingLotCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    address: Optional[str] = None
    description: Optional[str] = None
    total_capacity: int = Field(0, ge=0)


class ParkingLotUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    description: Optional[str] = None
    total_capacity: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None


class ParkingZoneCreate(BaseModel):
    lot_id: int
    code: str = Field(..., min_length=1, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    vehicle_type: str = Field("MOTORBIKE")
    capacity: int = Field(10, ge=0, le=500)
    floor: Optional[str] = "Tầng 1"
    description: Optional[str] = None
    auto_create_spots: bool = True


class ParkingZoneUpdate(BaseModel):
    name: Optional[str] = None
    vehicle_type: Optional[str] = None
    capacity: Optional[int] = Field(None, ge=0)
    floor: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ParkingSpotCreate(BaseModel):
    zone_id: int
    spot_code: str = Field(..., min_length=1, max_length=30)
    vehicle_type: str = Field("MOTORBIKE")
    row_index: int = 0
    col_index: int = 0
    notes: Optional[str] = None


class ParkingSpotUpdate(BaseModel):
    status: Optional[str] = None  # AVAILABLE, OCCUPIED, RESERVED, MAINTENANCE
    vehicle_type: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        val = v.upper()
        if val not in {"AVAILABLE", "OCCUPIED", "RESERVED", "MAINTENANCE"}:
            raise ValueError("Trạng thái vị trí không hợp lệ.")
        return val


# --- Vehicles ---
class VehicleCreate(BaseModel):
    plate_number: str = Field(..., min_length=4, max_length=30)
    vehicle_type: str = Field("MOTORBIKE")
    owner_name: Optional[str] = Field(None, max_length=120)
    owner_phone: Optional[str] = Field(None, max_length=30)
    color: Optional[str] = Field(None, max_length=40)
    notes: Optional[str] = None
    status: str = Field("ACTIVE")

    @field_validator("vehicle_type")
    @classmethod
    def validate_vtype(cls, v: str) -> str:
        val = v.upper()
        if val not in {"MOTORBIKE", "CAR"}:
            raise ValueError("Loại xe phải là MOTORBIKE hoặc CAR.")
        return val


class VehicleUpdate(BaseModel):
    plate_number: Optional[str] = Field(None, min_length=4, max_length=30)
    vehicle_type: Optional[str] = None
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    color: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None


# --- Parking Sessions (Entry / Exit) ---
class VehicleEntryRequest(BaseModel):
    plate_number: str = Field(..., min_length=4, max_length=30)
    vehicle_type: str = Field("MOTORBIKE")
    spot_id: Optional[int] = None
    camera_id: Optional[int] = None
    recognition_log_id: Optional[int] = None
    entry_image_path: Optional[str] = None
    entry_plate_crop_path: Optional[str] = None
    owner_name: Optional[str] = None
    owner_phone: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("vehicle_type")
    @classmethod
    def validate_vtype(cls, v: str) -> str:
        val = v.upper()
        if val not in {"MOTORBIKE", "CAR"}:
            raise ValueError("Loại xe phải là MOTORBIKE hoặc CAR.")
        return val


class VehicleExitPreviewRequest(BaseModel):
    session_id: Optional[int] = None
    plate_number: Optional[str] = None
    pricing_rule_id: Optional[int] = None
    discount_amount: float = Field(0.0, ge=0)


class VehicleExitConfirmRequest(BaseModel):
    session_id: int
    pricing_rule_id: Optional[int] = None
    discount_amount: float = Field(0.0, ge=0)
    payment_method: str = Field("CASH")  # CASH, BANK_TRANSFER, WAIVED
    payment_status: str = Field("PAID")  # PAID, UNPAID
    reference_note: Optional[str] = None
    camera_id: Optional[int] = None
    recognition_log_id: Optional[int] = None
    exit_image_path: Optional[str] = None
    exit_plate_crop_path: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("payment_method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        val = v.upper()
        if val not in {"CASH", "BANK_TRANSFER", "WAIVED"}:
            raise ValueError("Phương thức thanh toán phải là CASH, BANK_TRANSFER hoặc WAIVED.")
        return val


# --- Pricing Rules ---
class PricingRuleCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    vehicle_type: str = Field("MOTORBIKE")
    pricing_mode: str = Field("HOURLY")
    base_price: float = Field(0.0, ge=0)
    hourly_price: float = Field(0.0, ge=0)
    first_hours_included: int = Field(1, ge=0)
    overnight_price: float = Field(0.0, ge=0)
    daily_price: float = Field(0.0, ge=0)
    max_daily_price: Optional[float] = Field(None, ge=0)
    rounding_rule: str = Field("CEIL_HOUR")
    grace_period_minutes: int = Field(15, ge=0, le=180)
    is_default: bool = False
    is_active: bool = True
    description: Optional[str] = None


class PricingRuleUpdate(BaseModel):
    name: Optional[str] = None
    pricing_mode: Optional[str] = None
    base_price: Optional[float] = Field(None, ge=0)
    hourly_price: Optional[float] = Field(None, ge=0)
    first_hours_included: Optional[int] = Field(None, ge=0)
    overnight_price: Optional[float] = Field(None, ge=0)
    daily_price: Optional[float] = Field(None, ge=0)
    max_daily_price: Optional[float] = Field(None, ge=0)
    rounding_rule: Optional[str] = None
    grace_period_minutes: Optional[int] = Field(None, ge=0, le=180)
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    description: Optional[str] = None


# --- Payments ---
class PaymentCreate(BaseModel):
    session_id: int
    amount: Optional[float] = Field(None, ge=0)
    discount_amount: float = Field(0.0, ge=0)
    payment_method: str = Field("CASH")
    reference_note: Optional[str] = None


# --- Cameras & Recognition ---
class CameraCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    camera_type: str = Field("WEBCAM")
    gate_role: str = Field("ENTRY")
    source_uri: str = Field("0")
    lot_id: Optional[int] = None
    is_enabled: bool = True
    notes: Optional[str] = None


class CameraUpdate(BaseModel):
    name: Optional[str] = None
    camera_type: Optional[str] = None
    gate_role: Optional[str] = None
    source_uri: Optional[str] = None
    is_enabled: Optional[bool] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class RecognitionConfirmRequest(BaseModel):
    recognition_log_id: int
    confirmed_plate: str = Field(..., min_length=4, max_length=30)


class SettingsBulkUpdate(BaseModel):
    settings: Dict[str, Any]

