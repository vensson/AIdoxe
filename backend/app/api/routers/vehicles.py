from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user
from app.db.session import get_db
from app.models.entities import ParkingSession, User, Vehicle
from app.schemas.schemas import VehicleCreate, VehicleUpdate
from app.services.audit_service import log_audit
from app.services.plate_utils import format_plate, normalize_plate

router = APIRouter(prefix="/api/vehicles", tags=["Vehicles"])


def _vehicle_dict(v: Vehicle, session_count: int = 0, active_session_id: Optional[int] = None) -> dict:
    return {
        "id": v.id,
        "plate_number": v.plate_number,
        "normalized_plate": v.normalized_plate,
        "vehicle_type": v.vehicle_type,
        "owner_name": v.owner_name,
        "owner_phone": v.owner_phone,
        "color": v.color,
        "notes": v.notes,
        "status": v.status,
        "is_demo": v.is_demo,
        "session_count": session_count,
        "active_session_id": active_session_id,
        "created_at": v.created_at,
        "updated_at": v.updated_at,
    }


@router.get("")
def list_vehicles(
    search: Optional[str] = Query(None),
    vehicle_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Vehicle)
    if search:
        raw = search.strip()
        norm = normalize_plate(raw)
        s = f"%{raw}%"
        q = q.filter(
            (Vehicle.plate_number.ilike(s))
            | (Vehicle.normalized_plate.ilike(f"%{norm}%"))
            | (Vehicle.owner_name.ilike(s))
            | (Vehicle.owner_phone.ilike(s))
        )
    if vehicle_type:
        q = q.filter(Vehicle.vehicle_type == vehicle_type.upper())
    if status:
        q = q.filter(Vehicle.status == status.upper())

    total = q.count()
    vehicles = (
        q.order_by(Vehicle.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = []
    for v in vehicles:
        scount = db.query(ParkingSession).filter(ParkingSession.vehicle_id == v.id).count()
        act = (
            db.query(ParkingSession.id)
            .filter(ParkingSession.vehicle_id == v.id, ParkingSession.status == "ACTIVE")
            .first()
        )
        items.append(_vehicle_dict(v, scount, act[0] if act else None))

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/check/{plate}")
def check_plate(
    plate: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = normalize_plate(plate)
    v = db.query(Vehicle).filter(Vehicle.normalized_plate == norm).first()
    active = (
        db.query(ParkingSession)
        .filter(ParkingSession.normalized_plate == norm, ParkingSession.status == "ACTIVE")
        .first()
    )
    return {
        "normalized_plate": norm,
        "exists": v is not None,
        "vehicle": _vehicle_dict(v) if v else None,
        "has_active_session": active is not None,
        "active_session_id": active.id if active else None,
    }


@router.post("", status_code=201)
def create_vehicle(
    payload: VehicleCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    norm = normalize_plate(payload.plate_number)
    if len(norm) < 4:
        raise HTTPException(status_code=400, detail="Biển số xe không hợp lệ.")
    if db.query(Vehicle).filter(Vehicle.normalized_plate == norm).first():
        raise HTTPException(status_code=409, detail=f"Biển số {format_plate(payload.plate_number)} đã tồn tại trong hệ thống.")

    v = Vehicle(
        plate_number=format_plate(payload.plate_number),
        normalized_plate=norm,
        vehicle_type=payload.vehicle_type.upper(),
        owner_name=payload.owner_name.strip() if payload.owner_name else None,
        owner_phone=payload.owner_phone.strip() if payload.owner_phone else None,
        color=payload.color.strip() if payload.color else None,
        notes=payload.notes,
        status=payload.status.upper(),
    )
    db.add(v)
    db.flush()
    log_audit(
        db,
        "CREATE_VEHICLE",
        current_user,
        "Vehicle",
        v.id,
        {"plate_number": v.plate_number, "vehicle_type": v.vehicle_type},
        get_client_ip(request),
    )
    db.commit()
    db.refresh(v)
    return _vehicle_dict(v)


@router.put("/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Không tìm thấy phương tiện.")

    if payload.plate_number is not None:
        norm = normalize_plate(payload.plate_number)
        if len(norm) < 4:
            raise HTTPException(status_code=400, detail="Biển số xe không hợp lệ.")
        dup = db.query(Vehicle).filter(Vehicle.normalized_plate == norm, Vehicle.id != v.id).first()
        if dup:
            raise HTTPException(status_code=409, detail="Biển số mới trùng với phương tiện khác.")
        v.plate_number = format_plate(payload.plate_number)
        v.normalized_plate = norm
    if payload.vehicle_type is not None:
        v.vehicle_type = payload.vehicle_type.upper()
    if payload.owner_name is not None:
        v.owner_name = payload.owner_name.strip() or None
    if payload.owner_phone is not None:
        v.owner_phone = payload.owner_phone.strip() or None
    if payload.color is not None:
        v.color = payload.color.strip() or None
    if payload.notes is not None:
        v.notes = payload.notes
    if payload.status is not None:
        v.status = payload.status.upper()

    log_audit(
        db,
        "UPDATE_VEHICLE",
        current_user,
        "Vehicle",
        v.id,
        {"plate_number": v.plate_number},
        get_client_ip(request),
    )
    db.commit()
    db.refresh(v)
    return _vehicle_dict(v)


@router.get("/{vehicle_id}/history")
def vehicle_history(
    vehicle_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not v:
        raise HTTPException(status_code=404, detail="Không tìm thấy phương tiện.")
    sessions = (
        db.query(ParkingSession)
        .filter(ParkingSession.vehicle_id == v.id)
        .order_by(ParkingSession.entry_time.desc())
        .limit(50)
        .all()
    )
    return {
        "vehicle": _vehicle_dict(v, len(sessions)),
        "sessions": [
            {
                "id": s.id,
                "session_code": s.session_code,
                "entry_time": s.entry_time,
                "exit_time": s.exit_time,
                "duration_minutes": s.duration_minutes,
                "status": s.status,
                "final_fee": s.final_fee,
                "payment_status": s.payment_status,
            }
            for s in sessions
        ],
    }

