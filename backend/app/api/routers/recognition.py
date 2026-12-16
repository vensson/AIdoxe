import json
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from app.ai.recognition_service import camera_manager, recognition_service
from app.api.deps import get_client_ip, get_current_user, require_roles
from app.core.config import settings
from app.db.session import get_db
from app.models.entities import Camera, ParkingSession, RecognitionLog, SystemSetting, User
from app.schemas.schemas import CameraCreate, CameraUpdate, RecognitionConfirmRequest
from app.services.audit_service import log_audit
from app.services.plate_utils import format_plate, normalize_plate

router = APIRouter(tags=["AI Recognition & Cameras"])


def _get_threshold(db: Session) -> float:
    setting = db.query(SystemSetting).filter(SystemSetting.key == "ai_confidence_threshold").first()
    if setting:
        try:
            return float(setting.value)
        except ValueError:
            pass
    return settings.DEFAULT_CONFIDENCE_THRESHOLD


def _save_recognition_log(
    db: Session,
    res,
    mode: str,
    camera_id: Optional[int] = None,
) -> RecognitionLog:
    rlog = RecognitionLog(
        camera_id=camera_id,
        mode=mode,
        raw_plate=res.raw_plate,
        normalized_plate=res.normalized_plate,
        ocr_mode=res.ocr_mode,
        confidence=res.confidence,
        bbox_json=json.dumps(res.bbox) if res.bbox else None,
        full_image_path=res.full_image_path,
        crop_image_path=res.crop_image_path,
        status=res.status,
        processing_ms=res.processing_ms,
        error_message=res.message if res.status == "ERROR" else None,
    )
    db.add(rlog)
    db.flush()
    return rlog


def _enrich_plate_context(db: Session, normalized_plate: Optional[str]) -> dict:
    if not normalized_plate:
        return {"has_active_session": False, "active_session": None}
    active = (
        db.query(ParkingSession)
        .filter(
            ParkingSession.normalized_plate == normalized_plate,
            ParkingSession.status == "ACTIVE",
        )
        .first()
    )
    if not active:
        return {"has_active_session": False, "active_session": None}
    return {
        "has_active_session": True,
        "active_session": {
            "id": active.id,
            "session_code": active.session_code,
            "plate_number": active.plate_number,
            "vehicle_type": active.vehicle_type,
            "entry_time": active.entry_time,
            "spot_id": active.spot_id,
        },
    }


@router.get("/api/recognition/status")
def recognition_status(
    current_user: User = Depends(get_current_user),
):
    return recognition_service.get_status()


@router.post("/api/recognition/image")
async def recognize_uploaded_image(
    request: Request,
    file: UploadFile = File(...),
    camera_id: Optional[int] = Form(None),
    mode: str = Form("UPLOAD"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="File ảnh trống.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Kích thước ảnh vượt quá giới hạn cho phép ({settings.MAX_UPLOAD_SIZE_MB} MB).",
        )

    threshold = _get_threshold(db)
    # Chạy inference trong threadpool để không làm treo FastAPI event loop
    res = await run_in_threadpool(
        recognition_service.recognize_from_bytes,
        content,
        threshold,
        True,
        "recognitions",
    )

    rlog = _save_recognition_log(db, res, mode=mode.upper(), camera_id=camera_id)
    if res.status == "ERROR":
        log_audit(
            db,
            action="AI_RECOGNITION_ERROR",
            user=current_user,
            entity_type="RecognitionLog",
            entity_id=rlog.id,
            details={"message": res.message},
            ip_address=get_client_ip(request),
        )
    if camera_id:
        cam = db.query(Camera).filter(Camera.id == camera_id).first()
        if cam:
            cam.last_recognition_at = datetime.now(timezone.utc)
    db.commit()

    context = _enrich_plate_context(db, res.normalized_plate)
    return {
        "recognition_log_id": rlog.id,
        "success": res.success,
        "status": res.status,
        "raw_plate": res.raw_plate,
        "normalized_plate": res.normalized_plate,
        "formatted_plate": res.formatted_plate,
        "ocr_mode": res.ocr_mode,
        "confidence": res.confidence,
        "det_confidence": res.det_confidence,
        "bbox": res.bbox,
        "suggested_vehicle_type": res.suggested_vehicle_type,
        "candidates": res.candidates,
        "full_image_url": f"/uploads/{res.full_image_path}" if res.full_image_path else None,
        "crop_image_url": f"/uploads/{res.crop_image_path}" if res.crop_image_path else None,
        "full_image_path": res.full_image_path,
        "crop_image_path": res.crop_image_path,
        "processing_ms": res.processing_ms,
        "message": res.message,
        "requires_confirmation": True,
        **context,
    }


@router.post("/api/recognition/webcam/{camera_id}")
async def recognize_from_webcam(
    camera_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Không tìm thấy camera.")
    if not cam.is_enabled:
        raise HTTPException(status_code=400, detail="Camera hiện đang bị tắt.")

    frame, err = await run_in_threadpool(camera_manager.capture_single_frame, cam.source_uri)
    if err or frame is None:
        cam.status = "ERROR"
        log_audit(
            db,
            action="CAMERA_CAPTURE_ERROR",
            user=current_user,
            entity_type="Camera",
            entity_id=cam.id,
            details={"error": err},
            ip_address=get_client_ip(request),
        )
        db.commit()
        raise HTTPException(status_code=503, detail=err or "Không thể chụp ảnh từ camera.")

    cam.status = "ONLINE"
    cam.last_recognition_at = datetime.now(timezone.utc)
    threshold = _get_threshold(db)
    res = await run_in_threadpool(
        recognition_service.recognize_from_frame,
        frame,
        threshold,
        True,
        "recognitions",
    )
    rlog = _save_recognition_log(db, res, mode="WEBCAM", camera_id=cam.id)
    db.commit()

    context = _enrich_plate_context(db, res.normalized_plate)
    return {
        "recognition_log_id": rlog.id,
        "camera_id": cam.id,
        "camera_name": cam.name,
        "success": res.success,
        "status": res.status,
        "raw_plate": res.raw_plate,
        "normalized_plate": res.normalized_plate,
        "formatted_plate": res.formatted_plate,
        "ocr_mode": res.ocr_mode,
        "confidence": res.confidence,
        "det_confidence": res.det_confidence,
        "bbox": res.bbox,
        "suggested_vehicle_type": res.suggested_vehicle_type,
        "candidates": res.candidates,
        "full_image_url": f"/uploads/{res.full_image_path}" if res.full_image_path else None,
        "crop_image_url": f"/uploads/{res.crop_image_path}" if res.crop_image_path else None,
        "full_image_path": res.full_image_path,
        "crop_image_path": res.crop_image_path,
        "processing_ms": res.processing_ms,
        "message": res.message,
        "requires_confirmation": True,
        **context,
    }


@router.post("/api/recognition/confirm")
def confirm_recognition(
    payload: RecognitionConfirmRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rlog = db.query(RecognitionLog).filter(RecognitionLog.id == payload.recognition_log_id).first()
    if not rlog:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản ghi nhận diện.")

    formatted = format_plate(payload.confirmed_plate)
    norm = normalize_plate(payload.confirmed_plate)
    was_corrected = bool(rlog.normalized_plate and rlog.normalized_plate != norm)

    rlog.corrected_plate = formatted
    rlog.was_corrected = was_corrected
    rlog.confirmed_by = current_user.id

    log_audit(
        db,
        action="CONFIRM_RECOGNITION" if not was_corrected else "CORRECT_PLATE_OCR",
        user=current_user,
        entity_type="RecognitionLog",
        entity_id=rlog.id,
        details={
            "raw_plate": rlog.raw_plate,
            "confirmed_plate": formatted,
            "was_corrected": was_corrected,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {
        "id": rlog.id,
        "confirmed_plate": formatted,
        "normalized_plate": norm,
        "was_corrected": was_corrected,
    }


@router.get("/api/recognition/history")
def recognition_history(
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    mode: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(RecognitionLog)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(
            (RecognitionLog.raw_plate.ilike(s))
            | (RecognitionLog.normalized_plate.ilike(s))
            | (RecognitionLog.corrected_plate.ilike(s))
        )
    if status:
        q = q.filter(RecognitionLog.status == status.upper())
    if mode:
        q = q.filter(RecognitionLog.mode == mode.upper())

    total = q.count()
    items = (
        q.order_by(RecognitionLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    cam_map = {c.id: c.name for c in db.query(Camera).all()}
    return {
        "items": [
            {
                "id": r.id,
                "camera_id": r.camera_id,
                "camera_name": cam_map.get(r.camera_id) if r.camera_id else None,
                "mode": r.mode,
                "raw_plate": r.raw_plate,
                "normalized_plate": r.normalized_plate,
                "corrected_plate": r.corrected_plate,
                "was_corrected": r.was_corrected,
                "ocr_mode": r.ocr_mode,
                "confidence": r.confidence,
                "bbox": json.loads(r.bbox_json) if r.bbox_json else None,
                "full_image_url": f"/uploads/{r.full_image_path}" if r.full_image_path else None,
                "crop_image_url": f"/uploads/{r.crop_image_path}" if r.crop_image_path else None,
                "status": r.status,
                "session_id": r.session_id,
                "processing_ms": r.processing_ms,
                "error_message": r.error_message,
                "created_at": r.created_at,
            }
            for r in items
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# --- Cameras CRUD ---
@router.get("/api/cameras")
def list_cameras(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cams = db.query(Camera).order_by(Camera.id.asc()).all()
    return {
        "items": [
            {
                "id": c.id,
                "code": c.code,
                "name": c.name,
                "camera_type": c.camera_type,
                "gate_role": c.gate_role,
                "source_uri": c.source_uri,
                "lot_id": c.lot_id,
                "is_enabled": c.is_enabled,
                "status": c.status,
                "last_recognition_at": c.last_recognition_at,
                "notes": c.notes,
                "created_at": c.created_at,
            }
            for c in cams
        ]
    }


@router.post("/api/cameras", status_code=201)
def create_camera(
    payload: CameraCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    if db.query(Camera).filter(Camera.code == code).first():
        raise HTTPException(status_code=400, detail="Mã camera đã tồn tại.")
    cam = Camera(
        code=code,
        name=payload.name.strip(),
        camera_type=payload.camera_type.upper(),
        gate_role=payload.gate_role.upper(),
        source_uri=payload.source_uri.strip(),
        lot_id=payload.lot_id,
        is_enabled=payload.is_enabled,
        status="OFFLINE",
        notes=payload.notes,
    )
    db.add(cam)
    db.flush()
    log_audit(db, "CREATE_CAMERA", current_user, "Camera", cam.id, {"code": code}, get_client_ip(request))
    db.commit()
    db.refresh(cam)
    return {"id": cam.id, "code": cam.code, "name": cam.name}


@router.put("/api/cameras/{camera_id}")
def update_camera(
    camera_id: int,
    payload: CameraUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    cam = db.query(Camera).filter(Camera.id == camera_id).first()
    if not cam:
        raise HTTPException(status_code=404, detail="Không tìm thấy camera.")
    for field in ("name", "camera_type", "gate_role", "source_uri", "is_enabled", "status", "notes"):
        val = getattr(payload, field)
        if val is not None:
            if field in ("camera_type", "gate_role", "status"):
                val = val.upper()
            setattr(cam, field, val)
    log_audit(db, "UPDATE_CAMERA", current_user, "Camera", cam.id, {"name": cam.name}, get_client_ip(request))
    db.commit()
    return {"id": cam.id, "name": cam.name, "is_enabled": cam.is_enabled, "status": cam.status}

