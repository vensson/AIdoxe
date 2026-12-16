import json
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models.entities import AuditLog, User


def log_audit(
    db: Session,
    action: str,
    user: Optional[User] = None,
    entity_type: Optional[str] = None,
    entity_id: Optional[Any] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details_json=json.dumps(details, ensure_ascii=False, default=str) if details else None,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry

