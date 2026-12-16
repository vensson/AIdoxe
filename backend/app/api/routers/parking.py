from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import ParkingLot, ParkingSession, ParkingSpot, ParkingZone, User
from app.schemas.schemas import (
    ParkingLotCreate,
    ParkingLotUpdate,
    ParkingSpotCreate,
    ParkingSpotUpdate,
    ParkingZoneCreate,
    ParkingZoneUpdate,
)
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/parking", tags=["Parking Management"])


@router.get("/lots")
def list_lots(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lots = db.query(ParkingLot).order_by(ParkingLot.id.asc()).all()
    result = []
    for lot in lots:
        spots = (
            db.query(ParkingSpot)
            .join(ParkingZone, ParkingSpot.zone_id == ParkingZone.id)
            .filter(ParkingZone.lot_id == lot.id, ParkingSpot.is_active == True)
            .all()
        )
        total = len(spots)
        occupied = sum(1 for s in spots if s.status == "OCCUPIED")
        available = sum(1 for s in spots if s.status == "AVAILABLE")
        maintenance = sum(1 for s in spots if s.status == "MAINTENANCE")
        result.append(
            {
                "id": lot.id,
                "code": lot.code,
                "name": lot.name,
                "address": lot.address,
                "description": lot.description,
                "total_capacity": total or lot.total_capacity,
                "occupied_spots": occupied,
                "available_spots": available,
                "maintenance_spots": maintenance,
                "is_active": lot.is_active,
                "created_at": lot.created_at,
            }
        )
    return {"items": result}


@router.post("/lots", status_code=201)
def create_lot(
    payload: ParkingLotCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(ParkingLot).filter(ParkingLot.code == code).first():
        raise HTTPException(status_code=400, detail="Mã bãi đỗ đã tồn tại.")
    lot = ParkingLot(
        code=code,
        name=payload.name.strip(),
        address=payload.address,
        description=payload.description,
        total_capacity=payload.total_capacity,
    )
    db.add(lot)
    db.flush()
    log_audit(db, "CREATE_PARKING_LOT", current_user, "ParkingLot", lot.id, {"code": code}, get_client_ip(request))
    db.commit()
    db.refresh(lot)
    return {"id": lot.id, "code": lot.code, "name": lot.name}


@router.put("/lots/{lot_id}")
def update_lot(
    lot_id: int,
    payload: ParkingLotUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    lot = db.query(ParkingLot).filter(ParkingLot.id == lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Không tìm thấy bãi đỗ.")
    for field in ("name", "address", "description", "total_capacity", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(lot, field, val)
    log_audit(db, "UPDATE_PARKING_LOT", current_user, "ParkingLot", lot.id, None, get_client_ip(request))
    db.commit()
    return {"id": lot.id, "name": lot.name, "is_active": lot.is_active}


@router.get("/zones")
def list_zones(
    lot_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingZone)
    if lot_id is not None:
        q = q.filter(ParkingZone.lot_id == lot_id)
    zones = q.order_by(ParkingZone.id.asc()).all()
    items = []
    for z in zones:
        spots = db.query(ParkingSpot).filter(ParkingSpot.zone_id == z.id, ParkingSpot.is_active == True).all()
        items.append(
            {
                "id": z.id,
                "lot_id": z.lot_id,
                "code": z.code,
                "name": z.name,
                "vehicle_type": z.vehicle_type,
                "capacity": len(spots) or z.capacity,
                "floor": z.floor,
                "description": z.description,
                "is_active": z.is_active,
                "available_count": sum(1 for s in spots if s.status == "AVAILABLE"),
                "occupied_count": sum(1 for s in spots if s.status == "OCCUPIED"),
                "maintenance_count": sum(1 for s in spots if s.status == "MAINTENANCE"),
            }
        )
    return {"items": items}


@router.post("/zones", status_code=201)
def create_zone(
    payload: ParkingZoneCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    lot = db.query(ParkingLot).filter(ParkingLot.id == payload.lot_id).first()
    if not lot:
        raise HTTPException(status_code=404, detail="Không tìm thấy bãi đỗ.")
    code = payload.code.strip().upper()
    if db.query(ParkingZone).filter(ParkingZone.lot_id == lot.id, ParkingZone.code == code).first():
        raise HTTPException(status_code=400, detail="Mã khu vực đã tồn tại trong bãi đỗ này.")

    zone = ParkingZone(
        lot_id=lot.id,
        code=code,
        name=payload.name.strip(),
        vehicle_type=payload.vehicle_type.upper(),
        capacity=payload.capacity,
        floor=payload.floor,
        description=payload.description,
    )
    db.add(zone)
    db.flush()

    created_spots = 0
    if payload.auto_create_spots and payload.capacity > 0:
        spot_vtype = "CAR" if zone.vehicle_type == "CAR" else "MOTORBIKE"
        cols = 5 if spot_vtype == "MOTORBIKE" else 4
        for i in range(payload.capacity):
            db.add(
                ParkingSpot(
                    zone_id=zone.id,
                    spot_code=f"{code}-{i + 1:02d}",
                    vehicle_type=spot_vtype,
                    status="AVAILABLE",
                    row_index=i // cols,
                    col_index=i % cols,
                    is_active=True,
                )
            )
            created_spots += 1

    log_audit(
        db,
        "CREATE_PARKING_ZONE",
        current_user,
        "ParkingZone",
        zone.id,
        {"code": code, "created_spots": created_spots},
        get_client_ip(request),
    )
    db.commit()
    return {"id": zone.id, "code": zone.code, "name": zone.name, "created_spots": created_spots}


@router.put("/zones/{zone_id}")
def update_zone(
    zone_id: int,
    payload: ParkingZoneUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    zone = db.query(ParkingZone).filter(ParkingZone.id == zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Không tìm thấy khu vực.")
    for field in ("name", "vehicle_type", "capacity", "floor", "description", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            setattr(zone, field, val.upper() if field == "vehicle_type" else val)
    log_audit(db, "UPDATE_PARKING_ZONE", current_user, "ParkingZone", zone.id, None, get_client_ip(request))
    db.commit()
    return {"id": zone.id, "name": zone.name}


@router.get("/spots")
def list_spots(
    zone_id: Optional[int] = Query(None),
    vehicle_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingSpot).filter(ParkingSpot.is_active == True)
    if zone_id is not None:
        q = q.filter(ParkingSpot.zone_id == zone_id)
    if vehicle_type:
        q = q.filter(ParkingSpot.vehicle_type == vehicle_type.upper())
    if status:
        q = q.filter(ParkingSpot.status == status.upper())
    if search:
        q = q.filter(ParkingSpot.spot_code.ilike(f"%{search.strip()}%"))

    spots = q.order_by(ParkingSpot.zone_id.asc(), ParkingSpot.row_index.asc(), ParkingSpot.col_index.asc(), ParkingSpot.spot_code.asc()).all()

    active_sessions = (
        db.query(ParkingSession)
        .filter(ParkingSession.status == "ACTIVE", ParkingSession.spot_id.isnot(None))
        .all()
    )
    sess_by_spot = {s.spot_id: s for s in active_sessions}

    zone_map = {z.id: z for z in db.query(ParkingZone).all()}

    items = []
    for sp in spots:
        active = sess_by_spot.get(sp.id)
        z = zone_map.get(sp.zone_id)
        items.append(
            {
                "id": sp.id,
                "zone_id": sp.zone_id,
                "zone_name": z.name if z else None,
                "zone_code": z.code if z else None,
                "spot_code": sp.spot_code,
                "vehicle_type": sp.vehicle_type,
                "status": sp.status,
                "row_index": sp.row_index,
                "col_index": sp.col_index,
                "notes": sp.notes,
                "active_session": (
                    {
                        "id": active.id,
                        "session_code": active.session_code,
                        "plate_number": active.plate_number,
                        "vehicle_type": active.vehicle_type,
                        "entry_time": active.entry_time,
                    }
                    if active
                    else None
                ),
            }
        )
    return {"items": items, "total": len(items)}


@router.get("/spots/available")
def available_spots(
    vehicle_type: Optional[str] = Query(None),
    zone_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ParkingSpot).filter(
        ParkingSpot.is_active == True, ParkingSpot.status == "AVAILABLE"
    )
    if vehicle_type:
        q = q.filter(ParkingSpot.vehicle_type == vehicle_type.upper())
    if zone_id is not None:
        q = q.filter(ParkingSpot.zone_id == zone_id)
    spots = q.order_by(ParkingSpot.zone_id.asc(), ParkingSpot.spot_code.asc()).all()
    zone_map = {z.id: z.name for z in db.query(ParkingZone).all()}
    return {
        "items": [
            {
                "id": s.id,
                "zone_id": s.zone_id,
                "zone_name": zone_map.get(s.zone_id),
                "spot_code": s.spot_code,
                "vehicle_type": s.vehicle_type,
            }
            for s in spots
        ],
        "total": len(spots),
    }


@router.post("/spots", status_code=201)
def create_spot(
    payload: ParkingSpotCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    zone = db.query(ParkingZone).filter(ParkingZone.id == payload.zone_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="Không tìm thấy khu vực.")
    code = payload.spot_code.strip().upper()
    if db.query(ParkingSpot).filter(ParkingSpot.zone_id == zone.id, ParkingSpot.spot_code == code).first():
        raise HTTPException(status_code=400, detail="Mã vị trí đã tồn tại trong khu vực này.")
    spot = ParkingSpot(
        zone_id=zone.id,
        spot_code=code,
        vehicle_type=payload.vehicle_type.upper(),
        status="AVAILABLE",
        row_index=payload.row_index,
        col_index=payload.col_index,
        notes=payload.notes,
    )
    db.add(spot)
    db.flush()
    log_audit(db, "CREATE_PARKING_SPOT", current_user, "ParkingSpot", spot.id, {"spot_code": code}, get_client_ip(request))
    db.commit()
    return {"id": spot.id, "spot_code": spot.spot_code, "status": spot.status}


@router.put("/spots/{spot_id}")
def update_spot(
    spot_id: int,
    payload: ParkingSpotUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER", "STAFF"])),
    db: Session = Depends(get_db),
):
    spot = db.query(ParkingSpot).filter(ParkingSpot.id == spot_id).first()
    if not spot:
        raise HTTPException(status_code=404, detail="Không tìm thấy vị trí đỗ.")

    if payload.status is not None:
        new_status = payload.status.upper()
        active = (
            db.query(ParkingSession)
            .filter(ParkingSession.spot_id == spot.id, ParkingSession.status == "ACTIVE")
            .first()
        )
        if active and new_status in {"AVAILABLE", "MAINTENANCE"}:
            raise HTTPException(
                status_code=400,
                detail=f"Vị trí đang có xe {active.plate_number} gửi. Không thể đổi trạng thái sang {new_status}.",
            )
        spot.status = new_status
    if payload.vehicle_type is not None:
        spot.vehicle_type = payload.vehicle_type.upper()
    if payload.notes is not None:
        spot.notes = payload.notes
    if payload.is_active is not None:
        spot.is_active = payload.is_active

    log_audit(
        db,
        "UPDATE_PARKING_SPOT",
        current_user,
        "ParkingSpot",
        spot.id,
        {"status": spot.status, "notes": spot.notes},
        get_client_ip(request),
    )
    db.commit()
    return {"id": spot.id, "spot_code": spot.spot_code, "status": spot.status, "notes": spot.notes}


@router.get("/map")
def parking_map(
    lot_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lot_q = db.query(ParkingLot).filter(ParkingLot.is_active == True)
    if lot_id:
        lot_q = lot_q.filter(ParkingLot.id == lot_id)
    lots = lot_q.order_by(ParkingLot.id.asc()).all()

    active_sessions = (
        db.query(ParkingSession)
        .filter(ParkingSession.status == "ACTIVE", ParkingSession.spot_id.isnot(None))
        .all()
    )
    sess_by_spot = {s.spot_id: s for s in active_sessions}

    result = []
    for lot in lots:
        zones = (
            db.query(ParkingZone)
            .filter(ParkingZone.lot_id == lot.id, ParkingZone.is_active == True)
            .order_by(ParkingZone.id.asc())
            .all()
        )
        zones_data = []
        for z in zones:
            spots = (
                db.query(ParkingSpot)
                .filter(ParkingSpot.zone_id == z.id, ParkingSpot.is_active == True)
                .order_by(ParkingSpot.row_index.asc(), ParkingSpot.col_index.asc(), ParkingSpot.spot_code.asc())
                .all()
            )
            spots_data = []
            for sp in spots:
                act = sess_by_spot.get(sp.id)
                spots_data.append(
                    {
                        "id": sp.id,
                        "spot_code": sp.spot_code,
                        "vehicle_type": sp.vehicle_type,
                        "status": sp.status,
                        "row_index": sp.row_index,
                        "col_index": sp.col_index,
                        "notes": sp.notes,
                        "active_session": (
                            {
                                "id": act.id,
                                "session_code": act.session_code,
                                "plate_number": act.plate_number,
                                "entry_time": act.entry_time,
                            }
                            if act
                            else None
                        ),
                    }
                )
            zones_data.append(
                {
                    "id": z.id,
                    "code": z.code,
                    "name": z.name,
                    "vehicle_type": z.vehicle_type,
                    "floor": z.floor,
                    "spots": spots_data,
                    "available_count": sum(1 for s in spots if s.status == "AVAILABLE"),
                    "occupied_count": sum(1 for s in spots if s.status == "OCCUPIED"),
                    "maintenance_count": sum(1 for s in spots if s.status == "MAINTENANCE"),
                }
            )
        result.append(
            {
                "id": lot.id,
                "code": lot.code,
                "name": lot.name,
                "address": lot.address,
                "zones": zones_data,
            }
        )
    return {"lots": result}

