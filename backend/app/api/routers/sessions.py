import csv
import io
import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import (
    ParkingSession,
    ParkingSpot,
    ParkingZone,
    Payment,
    RecognitionLog,
    User,
    Vehicle,
)
from app.schemas.schemas import (
    VehicleEntryRequest,
    VehicleExitConfirmRequest,
    VehicleExitPreviewRequest,
)
from app.services.audit_service import log_audit
from app.services.plate_utils import format_plate, normalize_plate
from app.services.pricing_service import (
    calculate_parking_fee,
    get_active_pricing_rule,
    serialize_pricing_snapshot,
)

router = APIRouter(prefix="/api/sessions", tags=["Parking Sessions"])


def _session_dict(s: ParkingSession, db: Session) -> dict:
    spot_code = None
    zone_name = None
    if s.spot_id:
        sp = db.query(ParkingSpot).filter(ParkingSpot.id == s.spot_id).first()
        if sp:
            spot_code = sp.spot_code
            z = db.query(ParkingZone).filter(ParkingZone.id == sp.zone_id).first()
            zone_name = z.name if z else None
    return {
        "id": s.id,
        "session_code": s.session_code,
        "vehicle_id": s.vehicle_id,
        "plate_number": s.plate_number,
        "normalized_plate": s.normalized_plate,
        "vehicle_type": s.vehicle_type,
        "spot_id": s.spot_id,
        "spot_code": spot_code,
        "zone_name": zone_name,
        "entry_time": s.entry_time,
        "exit_time": s.exit_time,
        "duration_minutes": s.duration_minutes,
        "status": s.status,
        "entry_image_path": s.entry_image_path,
        "exit_image_path": s.exit_image_path,
        "entry_plate_crop_path": s.entry_plate_crop_path,
        "exit_plate_crop_path": s.exit_plate_crop_path,
        "pricing_rule_id": s.pricing_rule_id,
        "pricing_snapshot_json": s.pricing_snapshot_json,
        "calculated_fee": s.calculated_fee,
        "discount_amount": s.discount_amount,
        "final_fee": s.final_fee,
        "payment_status": s.payment_status,
        "notes": s.notes,
        "is_demo": s.is_demo,
        "created_at": s.created_at,
    }


@router.get("")
def list_sessions(
    search: Optional[str] = Query(None),
    vehicle_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    payment_status: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingSession)
    if search:
        raw = search.strip()
        norm = normalize_plate(raw)
        q = q.filter(
            (ParkingSession.plate_number.ilike(f"%{raw}%"))
            | (ParkingSession.normalized_plate.ilike(f"%{norm}%"))
            | (ParkingSession.session_code.ilike(f"%{raw}%"))
        )
    if vehicle_type:
        q = q.filter(ParkingSession.vehicle_type == vehicle_type.upper())
    if status:
        q = q.filter(ParkingSession.status == status.upper())
    if payment_status:
        q = q.filter(ParkingSession.payment_status == payment_status.upper())
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            q = q.filter(ParkingSession.entry_time >= dt_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            if len(date_to) == 10:
                dt_to = dt_to.replace(hour=23, minute=59, second=59)
            q = q.filter(ParkingSession.entry_time <= dt_to)
        except ValueError:
            pass

    total = q.count()
    items = (
        q.order_by(ParkingSession.entry_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [_session_dict(s, db) for s in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/active")
def list_active_sessions(
    search: Optional[str] = Query(None),
    vehicle_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingSession).filter(ParkingSession.status == "ACTIVE")
    if search:
        raw = search.strip()
        norm = normalize_plate(raw)
        q = q.filter(
            (ParkingSession.plate_number.ilike(f"%{raw}%"))
            | (ParkingSession.normalized_plate.ilike(f"%{norm}%"))
            | (ParkingSession.session_code.ilike(f"%{raw}%"))
        )
    if vehicle_type:
        q = q.filter(ParkingSession.vehicle_type == vehicle_type.upper())
    items = q.order_by(ParkingSession.entry_time.desc()).all()
    return {"items": [_session_dict(s, db) for s in items], "total": len(items)}


@router.get("/export/csv")
def export_sessions_csv(
    status: Optional[str] = Query(None),
    vehicle_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingSession)
    if status:
        q = q.filter(ParkingSession.status == status.upper())
    if vehicle_type:
        q = q.filter(ParkingSession.vehicle_type == vehicle_type.upper())
    rows = q.order_by(ParkingSession.entry_time.desc()).limit(5000).all()

    buf = io.StringIO()
    buf.write("\ufeff")  # UTF-8 BOM for Excel Vietnamese support
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Mã phiên",
            "Biển số",
            "Loại xe",
            "Giờ vào",
            "Giờ ra",
            "Thời lượng (phút)",
            "Trạng thái",
            "Phí gốc (VNĐ)",
            "Giảm giá (VNĐ)",
            "Thành tiền (VNĐ)",
            "Thanh toán",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.session_code,
                r.plate_number,
                "Xe máy" if r.vehicle_type == "MOTORBIKE" else "Ô tô",
                r.entry_time.isoformat() if r.entry_time else "",
                r.exit_time.isoformat() if r.exit_time else "",
                r.duration_minutes or "",
                r.status,
                int(r.calculated_fee or 0),
                int(r.discount_amount or 0),
                int(r.final_fee or 0),
                r.payment_status,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=lich_su_gui_xe.csv"},
    )


@router.post("/entry", status_code=201)
def vehicle_entry(
    payload: VehicleEntryRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = normalize_plate(payload.plate_number)
    if len(norm) < 4:
        raise HTTPException(status_code=400, detail="Biển số xe không hợp lệ.")
    formatted = format_plate(payload.plate_number)

    # 1. Kiểm tra phiên đang mở (chống tạo phiên trùng)
    existing_active = (
        db.query(ParkingSession)
        .filter(ParkingSession.normalized_plate == norm, ParkingSession.status == "ACTIVE")
        .first()
    )
    if existing_active:
        raise HTTPException(
            status_code=409,
            detail=f"Xe biển số {formatted} hiện đang có phiên gửi mở ({existing_active.session_code}). Không thể tạo phiên trùng.",
        )

    # 2. Tìm hoặc tạo phương tiện
    vehicle = db.query(Vehicle).filter(Vehicle.normalized_plate == norm).first()
    if not vehicle:
        vehicle = Vehicle(
            plate_number=formatted,
            normalized_plate=norm,
            vehicle_type=payload.vehicle_type.upper(),
            owner_name=payload.owner_name.strip() if payload.owner_name else None,
            owner_phone=payload.owner_phone.strip() if payload.owner_phone else None,
            status="ACTIVE",
        )
        db.add(vehicle)
        db.flush()
    else:
        if payload.owner_name and not vehicle.owner_name:
            vehicle.owner_name = payload.owner_name.strip()
        if payload.owner_phone and not vehicle.owner_phone:
            vehicle.owner_phone = payload.owner_phone.strip()

    # 3. Kiểm tra & phân bổ vị trí đỗ
    spot = None
    if payload.spot_id is not None:
        spot = db.query(ParkingSpot).filter(ParkingSpot.id == payload.spot_id, ParkingSpot.is_active == True).first()
        if not spot:
            raise HTTPException(status_code=404, detail="Không tìm thấy vị trí đỗ đã chọn.")
        if spot.status != "AVAILABLE":
            raise HTTPException(
                status_code=409,
                detail=f"Vị trí {spot.spot_code} hiện không trống (trạng thái: {spot.status}).",
            )
    else:
        spot = (
            db.query(ParkingSpot)
            .filter(
                ParkingSpot.is_active == True,
                ParkingSpot.status == "AVAILABLE",
                ParkingSpot.vehicle_type == payload.vehicle_type.upper(),
            )
            .order_by(ParkingSpot.zone_id.asc(), ParkingSpot.spot_code.asc())
            .first()
        )
        if not spot:
            raise HTTPException(
                status_code=409,
                detail=f"Bãi đỗ hiện đã hết chỗ trống cho {'xe máy' if payload.vehicle_type.upper() == 'MOTORBIKE' else 'ô tô'}.",
            )

    # 4. Lấy bảng giá mặc định cho loại xe
    rule = get_active_pricing_rule(db, payload.vehicle_type.upper())

    now = datetime.now(timezone.utc)
    sess_code = f"IN-{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"

    session = ParkingSession(
        session_code=sess_code,
        vehicle_id=vehicle.id,
        plate_number=formatted,
        normalized_plate=norm,
        vehicle_type=payload.vehicle_type.upper(),
        spot_id=spot.id,
        entry_time=now,
        status="ACTIVE",
        entry_image_path=payload.entry_image_path,
        entry_plate_crop_path=payload.entry_plate_crop_path,
        entry_camera_id=payload.camera_id,
        entry_staff_id=current_user.id,
        pricing_rule_id=rule.id if rule else None,
        payment_status="UNPAID",
        notes=payload.notes,
    )
    spot.status = "OCCUPIED"
    db.add(session)

    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Xung đột dữ liệu: xe đã có phiên mở hoặc vị trí đỗ vừa được sử dụng.",
        )

    # Liên kết recognition log nếu có
    if payload.recognition_log_id:
        rlog = db.query(RecognitionLog).filter(RecognitionLog.id == payload.recognition_log_id).first()
        if rlog:
            rlog.session_id = session.id
            rlog.confirmed_by = current_user.id
            if rlog.normalized_plate and rlog.normalized_plate != norm:
                rlog.was_corrected = True
                rlog.corrected_plate = formatted

    log_audit(
        db,
        action="VEHICLE_ENTRY",
        user=current_user,
        entity_type="ParkingSession",
        entity_id=session.id,
        details={
            "session_code": session.session_code,
            "plate_number": formatted,
            "vehicle_type": session.vehicle_type,
            "spot_code": spot.spot_code,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(session)
    return _session_dict(session, db)


@router.post("/exit/preview")
def preview_vehicle_exit(
    payload: VehicleExitPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = None
    if payload.session_id:
        session = db.query(ParkingSession).filter(ParkingSession.id == payload.session_id).first()
    elif payload.plate_number:
        norm = normalize_plate(payload.plate_number)
        session = (
            db.query(ParkingSession)
            .filter(ParkingSession.normalized_plate == norm, ParkingSession.status == "ACTIVE")
            .first()
        )
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên gửi xe đang hoạt động.")
    if session.status != "ACTIVE":
        raise HTTPException(status_code=400, detail=f"Phiên {session.session_code} đã kết thúc (trạng thái: {session.status}).")

    rule = get_active_pricing_rule(db, session.vehicle_type, payload.pricing_rule_id or session.pricing_rule_id)
    if not rule:
        raise HTTPException(status_code=400, detail="Chưa cấu hình bảng giá cho loại xe này.")

    now = datetime.now(timezone.utc)
    duration_min, calc_fee, final_fee, breakdown = calculate_parking_fee(
        entry_time=session.entry_time,
        exit_time=now,
        rule=rule,
        discount_amount=payload.discount_amount,
    )

    return {
        "session": _session_dict(session, db),
        "preview_exit_time": now,
        "duration_minutes": duration_min,
        "calculated_fee": calc_fee,
        "discount_amount": breakdown["discount_amount"],
        "final_fee": final_fee,
        "pricing_breakdown": breakdown,
    }


@router.post("/exit/confirm")
def confirm_vehicle_exit(
    payload: VehicleExitConfirmRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ParkingSession).filter(ParkingSession.id == payload.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên gửi xe.")
    if session.status != "ACTIVE":
        raise HTTPException(
            status_code=409,
            detail=f"Phiên {session.session_code} đã được hoàn tất trước đó (trạng thái: {session.status}). Không thể xuất xe 2 lần.",
        )

    rule = get_active_pricing_rule(db, session.vehicle_type, payload.pricing_rule_id or session.pricing_rule_id)
    if not rule:
        raise HTTPException(status_code=400, detail="Chưa cấu hình bảng giá cho loại xe này.")

    now = datetime.now(timezone.utc)
    duration_min, calc_fee, final_fee, breakdown = calculate_parking_fee(
        entry_time=session.entry_time,
        exit_time=now,
        rule=rule,
        discount_amount=payload.discount_amount,
    )

    pay_method = payload.payment_method.upper()
    if pay_method == "WAIVED":
        final_fee = 0.0
        pay_status = "WAIVED"
    else:
        pay_status = "PAID" if payload.payment_status.upper() == "PAID" else "UNPAID"

    session.exit_time = now
    session.duration_minutes = duration_min
    session.status = "COMPLETED"
    session.exit_staff_id = current_user.id
    session.exit_camera_id = payload.camera_id
    session.exit_image_path = payload.exit_image_path
    session.exit_plate_crop_path = payload.exit_plate_crop_path
    session.pricing_rule_id = rule.id
    session.pricing_snapshot_json = serialize_pricing_snapshot(breakdown)
    session.calculated_fee = calc_fee
    session.discount_amount = breakdown["discount_amount"]
    session.final_fee = final_fee
    session.payment_status = pay_status
    if payload.notes:
        session.notes = f"{session.notes}\n{payload.notes}".strip() if session.notes else payload.notes

    # Giải phóng vị trí đỗ
    if session.spot_id:
        spot = db.query(ParkingSpot).filter(ParkingSpot.id == session.spot_id).first()
        if spot and spot.status == "OCCUPIED":
            spot.status = "AVAILABLE"

    # Tạo bản ghi thanh toán
    receipt_code = f"PAY-{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
    payment = Payment(
        receipt_code=receipt_code,
        session_id=session.id,
        amount=calc_fee,
        discount_amount=breakdown["discount_amount"],
        net_amount=final_fee,
        payment_method=pay_method,
        payment_status="PAID" if pay_status in {"PAID", "WAIVED"} else "UNPAID",
        reference_note=payload.reference_note,
        paid_at=now if pay_status in {"PAID", "WAIVED"} else None,
        processed_by=current_user.id,
    )
    db.add(payment)

    if payload.recognition_log_id:
        rlog = db.query(RecognitionLog).filter(RecognitionLog.id == payload.recognition_log_id).first()
        if rlog:
            rlog.session_id = session.id
            rlog.confirmed_by = current_user.id

    log_audit(
        db,
        action="VEHICLE_EXIT",
        user=current_user,
        entity_type="ParkingSession",
        entity_id=session.id,
        details={
            "session_code": session.session_code,
            "plate_number": session.plate_number,
            "duration_minutes": duration_min,
            "final_fee": final_fee,
            "payment_method": pay_method,
            "payment_status": pay_status,
            "receipt_code": receipt_code,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(session)
    db.refresh(payment)

    return {
        "session": _session_dict(session, db),
        "payment": {
            "id": payment.id,
            "receipt_code": payment.receipt_code,
            "amount": payment.amount,
            "discount_amount": payment.discount_amount,
            "net_amount": payment.net_amount,
            "payment_method": payment.payment_method,
            "payment_status": payment.payment_status,
            "paid_at": payment.paid_at,
        },
    }


@router.post("/{session_id}/cancel")
def cancel_session(
    session_id: int,
    request: Request,
    reason: str = Query("Hủy bởi quản trị viên"),
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    session = db.query(ParkingSession).filter(ParkingSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên gửi xe.")
    if session.status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Chỉ có thể hủy phiên đang hoạt động.")

    session.status = "CANCELLED"
    session.exit_time = datetime.now(timezone.utc)
    session.notes = f"{session.notes or ''}\n[Hủy]: {reason}".strip()
    if session.spot_id:
        spot = db.query(ParkingSpot).filter(ParkingSpot.id == session.spot_id).first()
        if spot and spot.status == "OCCUPIED":
            spot.status = "AVAILABLE"

    log_audit(
        db,
        action="CANCEL_SESSION",
        user=current_user,
        entity_type="ParkingSession",
        entity_id=session.id,
        details={"reason": reason},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Đã hủy phiên gửi xe và giải phóng vị trí.", "session_id": session.id}


@router.get("/{session_id}")
def get_session_detail(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ParkingSession).filter(ParkingSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên gửi xe.")
    payments = db.query(Payment).filter(Payment.session_id == session.id).all()
    data = _session_dict(session, db)
    data["payments"] = [
        {
            "id": p.id,
            "receipt_code": p.receipt_code,
            "amount": p.amount,
            "discount_amount": p.discount_amount,
            "net_amount": p.net_amount,
            "payment_method": p.payment_method,
            "payment_status": p.payment_status,
            "reference_note": p.reference_note,
            "paid_at": p.paid_at,
        }
        for p in payments
    ]
    return data

