from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.entities import User
from app.schemas.schemas import ChangePasswordRequest, LoginRequest, LoginResponse, ProfileUpdate, UserOut
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.username == payload.username.strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        log_audit(
            db,
            action="LOGIN_FAILED",
            entity_type="User",
            details={"username": payload.username},
            ip_address=get_client_ip(request),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tên đăng nhập hoặc mật khẩu không chính xác.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa. Vui lòng liên hệ quản trị viên.",
        )

    token = create_access_token(
        subject=user.username,
        role=user.role,
        extra_claims={"uid": user.id, "full_name": user.full_name},
    )
    user.last_login_at = datetime.now(timezone.utc)
    log_audit(
        db,
        action="LOGIN_SUCCESS",
        user=user,
        entity_type="User",
        entity_id=user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(user)

    response.set_cookie(
        key=settings.COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return LoginResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    log_audit(
        db,
        action="LOGOUT",
        user=current_user,
        entity_type="User",
        entity_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    response.delete_cookie(key=settings.COOKIE_NAME)
    return {"message": "Đăng xuất thành công."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.email is not None:
        email = payload.email.strip() or None
        if email:
            dup = db.query(User).filter(User.email == email, User.id != current_user.id).first()
            if dup:
                raise HTTPException(status_code=400, detail="Email đã được sử dụng bởi tài khoản khác.")
        current_user.email = email
    if payload.phone is not None:
        current_user.phone = payload.phone.strip() or None

    log_audit(
        db,
        action="UPDATE_PROFILE",
        user=current_user,
        entity_type="User",
        entity_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng.")
    if payload.current_password == payload.new_password:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải khác mật khẩu hiện tại.")

    current_user.password_hash = hash_password(payload.new_password)
    log_audit(
        db,
        action="CHANGE_PASSWORD",
        user=current_user,
        entity_type="User",
        entity_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return {"message": "Đổi mật khẩu thành công."}

