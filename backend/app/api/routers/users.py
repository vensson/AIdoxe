from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models.entities import AuditLog, User
from app.schemas.schemas import UserCreate, UserOut, UserUpdate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/users", tags=["Users & Staff"])


@router.get("")
def list_users(
    search: Optional[str] = Query(None),
    role: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(
            (User.username.ilike(s)) | (User.full_name.ilike(s)) | (User.email.ilike(s))
        )
    if role:
        q = q.filter(User.role == role.upper())
    if is_active is not None:
        q = q.filter(User.is_active == is_active)

    total = q.count()
    items = (
        q.order_by(User.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [UserOut.model_validate(u).model_dump() for u in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    payload: UserCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    username = payload.username.strip()
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail="Tên đăng nhập đã tồn tại.")
    if payload.email:
        if db.query(User).filter(User.email == payload.email.strip()).first():
            raise HTTPException(status_code=400, detail="Email đã tồn tại.")

    user = User(
        username=username,
        email=payload.email.strip() if payload.email else None,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role.upper(),
        phone=payload.phone.strip() if payload.phone else None,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit(
        db,
        action="CREATE_USER",
        user=current_user,
        entity_type="User",
        entity_id=user.id,
        details={"username": user.username, "role": user.role},
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên.")

    if user.id == current_user.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Không thể tự khóa tài khoản đang đăng nhập.")

    changes = {}
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
        changes["full_name"] = user.full_name
    if payload.email is not None:
        email = payload.email.strip() or None
        if email:
            dup = db.query(User).filter(User.email == email, User.id != user.id).first()
            if dup:
                raise HTTPException(status_code=400, detail="Email đã tồn tại.")
        user.email = email
    if payload.phone is not None:
        user.phone = payload.phone.strip() or None
    if payload.role is not None:
        user.role = payload.role.upper()
        changes["role"] = user.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
        changes["is_active"] = user.is_active
    if payload.password:
        user.password_hash = hash_password(payload.password)
        changes["password_reset"] = True

    log_audit(
        db,
        action="UPDATE_USER",
        user=current_user,
        entity_type="User",
        entity_id=user.id,
        details=changes,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.get("/{user_id}/activity")
def user_activity(
    user_id: int,
    limit: int = Query(30, ge=1, le=100),
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == user_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "items": [
            {
                "id": l.id,
                "action": l.action,
                "entity_type": l.entity_type,
                "entity_id": l.entity_id,
                "details_json": l.details_json,
                "ip_address": l.ip_address,
                "created_at": l.created_at,
            }
            for l in logs
        ]
    }

