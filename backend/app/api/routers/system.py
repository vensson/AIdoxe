from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.ai.recognition_service import recognition_service
from app.api.deps import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import AuditLog, SystemSetting, User
from app.schemas.schemas import SettingsBulkUpdate
from app.services.audit_service import log_audit

router = APIRouter(tags=["System & Audit"])


@router.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    ai_status = recognition_service.get_status()
    return {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else "error",
        "ai_models_present": ai_status["models"]["all_present"],
        "ai_loaded": ai_status["ready"],
    }


@router.get("/api/audit-logs")
def list_audit_logs(
    search: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(
            (AuditLog.username.ilike(s))
            | (AuditLog.action.ilike(s))
            | (AuditLog.details_json.ilike(s))
        )
    if action:
        q = q.filter(AuditLog.action == action.upper())

    total = q.count()
    logs = (
        q.order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [
            {
                "id": l.id,
                "user_id": l.user_id,
                "username": l.username,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details_json": l.details_json,
                "ip_address": l.ip_address,
                "created_at": l.created_at,
            }
            for l in logs
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/api/settings")
def get_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(SystemSetting).order_by(SystemSetting.category.asc(), SystemSetting.key.asc()).all()
    return {
        "items": [
            {
                "id": r.id,
                "key": r.key,
                "value": r.value,
                "value_type": r.value_type,
                "category": r.category,
                "description": r.description,
                "updated_at": r.updated_at,
            }
            for r in rows
        ]
    }


@router.put("/api/settings")
def update_settings(
    payload: SettingsBulkUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    updated_keys = []
    for k, v in payload.settings.items():
        row = db.query(SystemSetting).filter(SystemSetting.key == k).first()
        str_val = str(v).lower() if isinstance(v, bool) else str(v)
        if row:
            row.value = str_val
            row.updated_by = current_user.id
        else:
            db.add(
                SystemSetting(
                    key=k,
                    value=str_val,
                    value_type="STRING",
                    category="GENERAL",
                    updated_by=current_user.id,
                )
            )
        updated_keys.append(k)

    log_audit(
        db,
        action="UPDATE_SETTINGS",
        user=current_user,
        entity_type="SystemSetting",
        details={"keys": updated_keys},
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Đã cập nhật cài đặt hệ thống.", "updated_keys": updated_keys}

