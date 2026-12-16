from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.entities import (
    Camera,
    ParkingLot,
    ParkingSession,
    ParkingSpot,
    ParkingZone,
    Payment,
    PricingRule,
    SystemSetting,
    User,
    Vehicle,
)
from app.services.plate_utils import normalize_plate


def seed_core_data(db: Session) -> dict:
    """
    Khởi tạo dữ liệu nền tảng idempotent (không xóa hay ghi đè dữ liệu đang tồn tại):
    - Tài khoản Admin / Manager / Staff mặc định
    - Bãi đỗ chính, 3 khu vực (Khu A xe máy, Khu B ô tô, Khu C xe máy VIP), 40 vị trí đỗ
    - Bảng giá mặc định xe máy & ô tô
    - Camera cổng vào / cổng ra
    - Cài đặt hệ thống
    """
    created = {"users": 0, "lots": 0, "zones": 0, "spots": 0, "pricing_rules": 0, "cameras": 0, "settings": 0}

    # 1. Users
    default_users = [
        ("admin", "admin@smartparking.vn", "Quản trị viên Hệ thống", "Admin@123", "ADMIN", "0901000001"),
        ("manager", "manager@smartparking.vn", "Nguyễn Văn Quản Lý", "Manager@123", "MANAGER", "0901000002"),
        ("staff", "staff@smartparking.vn", "Trần Thị Nhân Viên", "Staff@123", "STAFF", "0901000003"),
    ]
    for username, email, full_name, pwd, role, phone in default_users:
        if not db.query(User).filter(User.username == username).first():
            db.add(
                User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    password_hash=hash_password(pwd),
                    role=role,
                    phone=phone,
                    is_active=True,
                )
            )
            created["users"] += 1
    db.flush()

    # 2. Parking Lot, Zones & Spots
    lot = db.query(ParkingLot).filter(ParkingLot.code == "LOT-MAIN").first()
    if not lot:
        lot = ParkingLot(
            code="LOT-MAIN",
            name="Bãi đỗ xe Trung tâm SmartParking AI",
            address="Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội",
            description="Bãi đỗ xe thông minh tích hợp nhận diện biển số AI PTMLe2",
            total_capacity=40,
            is_active=True,
        )
        db.add(lot)
        db.flush()
        created["lots"] += 1

    zone_specs = [
        ("A", "Khu A - Xe máy (Tầng 1)", "MOTORBIKE", 20, "Tầng 1", "A", 4, 5),
        ("B", "Khu B - Ô tô (Tầng 1)", "CAR", 12, "Tầng 1", "B", 3, 4),
        ("C", "Khu C - Xe máy có mái che", "MOTORBIKE", 8, "Tầng B1", "C", 2, 4),
    ]
    for zcode, zname, vtype, cap, floor, prefix, rows, cols in zone_specs:
        zone = (
            db.query(ParkingZone)
            .filter(ParkingZone.lot_id == lot.id, ParkingZone.code == zcode)
            .first()
        )
        if not zone:
            zone = ParkingZone(
                lot_id=lot.id,
                code=zcode,
                name=zname,
                vehicle_type=vtype,
                capacity=cap,
                floor=floor,
                is_active=True,
            )
            db.add(zone)
            db.flush()
            created["zones"] += 1

        idx = 1
        for r in range(rows):
            for c in range(cols):
                spot_code = f"{prefix}-{idx:02d}"
                exists = (
                    db.query(ParkingSpot)
                    .filter(ParkingSpot.zone_id == zone.id, ParkingSpot.spot_code == spot_code)
                    .first()
                )
                if not exists:
                    db.add(
                        ParkingSpot(
                            zone_id=zone.id,
                            spot_code=spot_code,
                            vehicle_type=vtype,
                            status="AVAILABLE",
                            row_index=r,
                            col_index=c,
                            is_active=True,
                        )
                    )
                    created["spots"] += 1
                idx += 1

    # 3. Pricing Rules
    if db.query(PricingRule).count() == 0:
        rules = [
            PricingRule(
                name="Giá chuẩn Xe máy (Theo giờ)",
                vehicle_type="MOTORBIKE",
                pricing_mode="HOURLY",
                base_price=5000,
                hourly_price=3000,
                first_hours_included=2,
                overnight_price=15000,
                daily_price=25000,
                max_daily_price=25000,
                rounding_rule="CEIL_HOUR",
                grace_period_minutes=15,
                is_default=True,
                is_active=True,
                description="Miễn phí 15 phút đầu. 2 giờ đầu 5.000đ, mỗi giờ tiếp theo 3.000đ, tối đa 25.000đ/ngày.",
            ),
            PricingRule(
                name="Giá chuẩn Ô tô (Theo giờ)",
                vehicle_type="CAR",
                pricing_mode="HOURLY",
                base_price=25000,
                hourly_price=15000,
                first_hours_included=1,
                overnight_price=80000,
                daily_price=150000,
                max_daily_price=150000,
                rounding_rule="CEIL_HOUR",
                grace_period_minutes=15,
                is_default=True,
                is_active=True,
                description="Miễn phí 15 phút đầu. Giờ đầu 25.000đ, mỗi giờ tiếp theo 15.000đ, tối đa 150.000đ/ngày.",
            ),
            PricingRule(
                name="Giá lượt Xe máy (Ban ngày)",
                vehicle_type="MOTORBIKE",
                pricing_mode="PER_TURN",
                base_price=5000,
                hourly_price=0,
                first_hours_included=0,
                overnight_price=10000,
                daily_price=15000,
                max_daily_price=15000,
                rounding_rule="CEIL_HOUR",
                grace_period_minutes=10,
                is_default=False,
                is_active=True,
                description="Thu đồng giá 5.000đ/lượt gửi trong ngày.",
            ),
            PricingRule(
                name="Giá ngày Ô tô",
                vehicle_type="CAR",
                pricing_mode="DAILY",
                base_price=120000,
                hourly_price=0,
                first_hours_included=0,
                overnight_price=80000,
                daily_price=120000,
                max_daily_price=120000,
                rounding_rule="CEIL_HOUR",
                grace_period_minutes=15,
                is_default=False,
                is_active=True,
                description="Gửi ô tô trọn ngày 120.000đ/ngày.",
            ),
        ]
        db.add_all(rules)
        created["pricing_rules"] = len(rules)

    # 4. Cameras
    default_cameras = [
        ("CAM-IN-01", "Camera Cổng Vào 01 (Webcam)", "WEBCAM", "ENTRY", "0", "Camera chính tại làn xe vào"),
        ("CAM-OUT-01", "Camera Cổng Ra 01 (Webcam)", "WEBCAM", "EXIT", "0", "Camera chính tại làn xe ra"),
    ]
    for code, name, ctype, role, uri, notes in default_cameras:
        if not db.query(Camera).filter(Camera.code == code).first():
            db.add(
                Camera(
                    code=code,
                    name=name,
                    camera_type=ctype,
                    gate_role=role,
                    source_uri=uri,
                    lot_id=lot.id,
                    is_enabled=True,
                    status="OFFLINE",
                    notes=notes,
                )
            )
            created["cameras"] += 1

    # 5. System Settings
    default_settings = [
        ("parking_name", "SmartParking AI - Bãi đỗ xe Trung tâm", "STRING", "GENERAL", "Tên hiển thị của bãi đỗ xe"),
        ("parking_address", "Số 1 Đại Cồ Việt, Hai Bà Trưng, Hà Nội", "STRING", "GENERAL", "Địa chỉ bãi đỗ xe"),
        ("parking_hotline", "1900 6868", "STRING", "GENERAL", "Số điện thoại hỗ trợ khách hàng"),
        ("ai_confidence_threshold", "0.80", "FLOAT", "AI", "Ngưỡng độ tin cậy tối thiểu để đánh dấu nhận diện đạt chuẩn (0.5 - 0.99)"),
        ("ai_save_evidence_images", "true", "BOOL", "AI", "Lưu ảnh toàn cảnh và ảnh crop biển số làm bằng chứng"),
        ("ai_require_manual_confirm", "true", "BOOL", "AI", "Bắt buộc nhân viên xác nhận biển số trước khi tạo phiên gửi xe"),
        ("timezone", "Asia/Ho_Chi_Minh", "STRING", "OPERATIONS", "Múi giờ vận hành hệ thống"),
        ("currency", "VND", "STRING", "OPERATIONS", "Đơn vị tiền tệ"),
        ("auto_assign_spot", "true", "BOOL", "OPERATIONS", "Tự động gợi ý vị trí trống gần nhất khi xe vào"),
    ]
    for key, val, vtype, cat, desc in default_settings:
        if not db.query(SystemSetting).filter(SystemSetting.key == key).first():
            db.add(
                SystemSetting(
                    key=key,
                    value=val,
                    value_type=vtype,
                    category=cat,
                    description=desc,
                )
            )
            created["settings"] += 1

    db.commit()
    return created


def seed_demo_data(db: Session) -> dict:
    """
    Thêm dữ liệu mẫu (được gắn cờ is_demo=True) để trình diễn dashboard, báo cáo và sơ đồ bãi đỗ.
    Không ghi đè hay xóa dữ liệu thật.
    """
    seed_core_data(db)
    if db.query(ParkingSession).filter(ParkingSession.is_demo == True).count() > 0:
        return {"skipped": True, "message": "Dữ liệu mẫu đã tồn tại."}

    admin = db.query(User).filter(User.username == "admin").first()
    staff = db.query(User).filter(User.username == "staff").first() or admin
    moto_rule = db.query(PricingRule).filter(PricingRule.vehicle_type == "MOTORBIKE", PricingRule.is_default == True).first()
    car_rule = db.query(PricingRule).filter(PricingRule.vehicle_type == "CAR", PricingRule.is_default == True).first()

    moto_spots = (
        db.query(ParkingSpot)
        .filter(ParkingSpot.vehicle_type == "MOTORBIKE", ParkingSpot.status == "AVAILABLE")
        .order_by(ParkingSpot.id.asc())
        .all()
    )
    car_spots = (
        db.query(ParkingSpot)
        .filter(ParkingSpot.vehicle_type == "CAR", ParkingSpot.status == "AVAILABLE")
        .order_by(ParkingSpot.id.asc())
        .all()
    )

    demo_vehicles_spec = [
        ("29H1-123.45", "MOTORBIKE", "Nguyễn Minh Anh", "0912345001", "Đỏ đen"),
        ("29E2-567.89", "MOTORBIKE", "Lê Hoàng Nam", "0912345002", "Trắng"),
        ("30F1-246.80", "MOTORBIKE", "Phạm Thu Hà", "0912345003", "Xanh dương"),
        ("29B1-998.12", "MOTORBIKE", "Vũ Đức Mạnh", "0912345004", "Đen nhám"),
        ("30A-123.45", "CAR", "Trần Quốc Bảo", "0988111222", "Trắng ngọc"),
        ("51G-888.88", "CAR", "Hoàng Gia Huy", "0988111333", "Đen"),
        ("30K-556.78", "CAR", "Đặng Thị Lan", "0988111444", "Bạc"),
        ("29D-334.21", "CAR", "Ngô Xuân Trường", "0988111555", "Xám"),
    ]

    vehicles = []
    for plate, vtype, owner, phone, color in demo_vehicles_spec:
        norm = normalize_plate(plate)
        v = db.query(Vehicle).filter(Vehicle.normalized_plate == norm).first()
        if not v:
            v = Vehicle(
                plate_number=plate,
                normalized_plate=norm,
                vehicle_type=vtype,
                owner_name=owner,
                owner_phone=phone,
                color=color,
                status="ACTIVE",
                is_demo=True,
            )
            db.add(v)
            db.flush()
        vehicles.append(v)

    now = datetime.now(timezone.utc)
    completed_count = 0
    active_count = 0

    # Tạo 12 phiên đã hoàn tất trong 6 ngày gần đây để biểu đồ doanh thu có dữ liệu thật từ SQLite
    historical_specs = [
        (0, 5, 180, 8000, "CASH"),
        (4, 5, 240, 70000, "BANK_TRANSFER"),
        (1, 4, 90, 5000, "CASH"),
        (5, 4, 150, 55000, "BANK_TRANSFER"),
        (2, 3, 300, 14000, "CASH"),
        (6, 3, 120, 40000, "CASH"),
        (3, 2, 200, 11000, "CASH"),
        (7, 2, 360, 100000, "BANK_TRANSFER"),
        (0, 1, 140, 8000, "CASH"),
        (4, 1, 180, 55000, "BANK_TRANSFER"),
        (1, 0, 110, 5000, "CASH"),
        (5, 0, 95, 40000, "CASH"),
    ]
    for idx, (v_idx, days_ago, dur_min, fee, method) in enumerate(historical_specs, start=1):
        v = vehicles[v_idx]
        exit_t = now - timedelta(days=days_ago, hours=2 if days_ago == 0 else 4)
        entry_t = exit_t - timedelta(minutes=dur_min)
        spot = moto_spots[idx % len(moto_spots)] if v.vehicle_type == "MOTORBIKE" else car_spots[idx % len(car_spots)]
        rule = moto_rule if v.vehicle_type == "MOTORBIKE" else car_rule
        sess_code = f"DEMO-HIS-{idx:04d}"
        if db.query(ParkingSession).filter(ParkingSession.session_code == sess_code).first():
            continue
        sess = ParkingSession(
            session_code=sess_code,
            vehicle_id=v.id,
            plate_number=v.plate_number,
            normalized_plate=v.normalized_plate,
            vehicle_type=v.vehicle_type,
            spot_id=spot.id if spot else None,
            entry_time=entry_t,
            exit_time=exit_t,
            duration_minutes=dur_min,
            status="COMPLETED",
            entry_staff_id=staff.id if staff else None,
            exit_staff_id=staff.id if staff else None,
            pricing_rule_id=rule.id if rule else None,
            calculated_fee=fee,
            discount_amount=0,
            final_fee=fee,
            payment_status="PAID",
            notes="Dữ liệu mẫu lịch sử",
            is_demo=True,
        )
        db.add(sess)
        db.flush()

        db.add(
            Payment(
                receipt_code=f"DEMO-PAY-{idx:04d}",
                session_id=sess.id,
                amount=fee,
                discount_amount=0,
                net_amount=fee,
                payment_method=method,
                payment_status="PAID",
                reference_note="Thanh toán dữ liệu mẫu",
                paid_at=exit_t,
                processed_by=staff.id if staff else None,
                is_demo=True,
            )
        )
        completed_count += 1

    # Tạo 4 phiên đang gửi hiện tại (2 xe máy, 2 ô tô) và đánh dấu OCCUPIED
    active_specs = [
        (2, 45, moto_spots[0] if len(moto_spots) > 0 else None),
        (3, 130, moto_spots[1] if len(moto_spots) > 1 else None),
        (6, 75, car_spots[0] if len(car_spots) > 0 else None),
        (7, 25, car_spots[1] if len(car_spots) > 1 else None),
    ]
    for idx, (v_idx, mins_ago, spot) in enumerate(active_specs, start=1):
        v = vehicles[v_idx]
        if (
            db.query(ParkingSession)
            .filter(ParkingSession.normalized_plate == v.normalized_plate, ParkingSession.status == "ACTIVE")
            .first()
        ):
            continue
        rule = moto_rule if v.vehicle_type == "MOTORBIKE" else car_rule
        sess = ParkingSession(
            session_code=f"DEMO-ACT-{idx:04d}",
            vehicle_id=v.id,
            plate_number=v.plate_number,
            normalized_plate=v.normalized_plate,
            vehicle_type=v.vehicle_type,
            spot_id=spot.id if spot else None,
            entry_time=now - timedelta(minutes=mins_ago),
            status="ACTIVE",
            entry_staff_id=staff.id if staff else None,
            pricing_rule_id=rule.id if rule else None,
            payment_status="UNPAID",
            notes="Xe đang gửi (dữ liệu mẫu)",
            is_demo=True,
        )
        db.add(sess)
        if spot:
            spot.status = "OCCUPIED"
        active_count += 1

    db.commit()
    return {
        "skipped": False,
        "demo_vehicles": len(vehicles),
        "demo_completed_sessions": completed_count,
        "demo_active_sessions": active_count,
    }


if __name__ == "__main__":
    import sys

    db = SessionLocal()
    try:
        if "--demo" in sys.argv:
            res = seed_demo_data(db)
            print("Seed demo completed:", res)
        else:
            res = seed_core_data(db)
            print("Seed core completed:", res)
    finally:
        db.close()

