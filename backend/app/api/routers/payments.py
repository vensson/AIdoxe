import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user
from app.db.session import get_db
from app.models.entities import ParkingSession, Payment, User
from app.schemas.schemas import PaymentCreate
from app.services.audit_service import log_audit

router = APIRouter(prefix="/api/payments", tags=["Payments"])


def _payment_dict(p: Payment, db: Session) -> dict:
    sess = db.query(ParkingSession).filter(ParkingSession.id == p.session_id).first()
    staff = db.query(User).filter(User.id == p.processed_by).first() if p.processed_by else None
    return {
        "id": p.id,
        "receipt_code": p.receipt_code,
        "session_id": p.session_id,
        "session_code": sess.session_code if sess else None,
        "plate_number": sess.plate_number if sess else None,
        "vehicle_type": sess.vehicle_type if sess else None,
        "entry_time": sess.entry_time if sess else None,
        "exit_time": sess.exit_time if sess else None,
        "duration_minutes": sess.duration_minutes if sess else None,
        "amount": p.amount,
        "discount_amount": p.discount_amount,
        "net_amount": p.net_amount,
        "payment_method": p.payment_method,
        "payment_status": p.payment_status,
        "reference_note": p.reference_note,
        "paid_at": p.paid_at,
        "processed_by_name": staff.full_name if staff else None,
        "is_demo": p.is_demo,
        "created_at": p.created_at,
    }


@router.get("")
def list_payments(
    search: Optional[str] = Query(None),
    payment_method: Optional[str] = Query(None),
    payment_status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Payment).join(ParkingSession, Payment.session_id == ParkingSession.id)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter(
            (Payment.receipt_code.ilike(s))
            | (ParkingSession.plate_number.ilike(s))
            | (ParkingSession.session_code.ilike(s))
        )
    if payment_method:
        q = q.filter(Payment.payment_method == payment_method.upper())
    if payment_status:
        q = q.filter(Payment.payment_status == payment_status.upper())

    total = q.count()
    items = (
        q.order_by(Payment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "items": [_payment_dict(p, db) for p in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("", status_code=201)
def create_or_confirm_payment(
    payload: PaymentCreate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ParkingSession).filter(ParkingSession.id == payload.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Không tìm thấy phiên gửi xe.")

    existing_paid = (
        db.query(Payment)
        .filter(Payment.session_id == session.id, Payment.payment_status == "PAID")
        .first()
    )
    if existing_paid:
        raise HTTPException(
            status_code=409,
            detail=f"Phiên {session.session_code} đã được thanh toán (biên nhận {existing_paid.receipt_code}). Không thể thanh toán trùng.",
        )

    now = datetime.now(timezone.utc)
    amt = float(payload.amount if payload.amount is not None else session.calculated_fee)
    disc = min(amt, max(0.0, float(payload.discount_amount or 0.0)))
    net = max(0.0, amt - disc)
    method = payload.payment_method.upper()
    if method == "WAIVED":
        net = 0.0

    # Cập nhật nếu đã có bản ghi UNPAID, ngược lại tạo mới
    unpaid = (
        db.query(Payment)
        .filter(Payment.session_id == session.id, Payment.payment_status == "UNPAID")
        .first()
    )
    if unpaid:
        unpaid.amount = amt
        unpaid.discount_amount = disc
        unpaid.net_amount = net
        unpaid.payment_method = method
        unpaid.payment_status = "PAID"
        unpaid.reference_note = payload.reference_note
        unpaid.paid_at = now
        unpaid.processed_by = current_user.id
        payment = unpaid
    else:
        payment = Payment(
            receipt_code=f"PAY-{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}",
            session_id=session.id,
            amount=amt,
            discount_amount=disc,
            net_amount=net,
            payment_method=method,
            payment_status="PAID",
            reference_note=payload.reference_note,
            paid_at=now,
            processed_by=current_user.id,
        )
        db.add(payment)

    session.payment_status = "WAIVED" if method == "WAIVED" else "PAID"
    session.discount_amount = disc
    session.final_fee = net

    log_audit(
        db,
        action="PAYMENT_CONFIRMED",
        user=current_user,
        entity_type="Payment",
        entity_id=session.id,
        details={
            "session_code": session.session_code,
            "net_amount": net,
            "method": method,
        },
        ip_address=get_client_ip(request),
    )
    db.commit()
    db.refresh(payment)
    return _payment_dict(payment, db)


@router.get("/{payment_id}")
def get_payment_receipt(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.query(Payment).filter(Payment.id == payment_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Không tìm thấy biên nhận thanh toán.")
    return _payment_dict(p, db)

