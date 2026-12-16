from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from app.api.deps import get_client_ip, get_current_user, require_roles
from app.db.session import get_db
from app.models.entities import PricingRule, User
from app.schemas.schemas import PricingRuleCreate, PricingRuleUpdate
from app.services.audit_service import log_audit
from app.services.pricing_service import calculate_parking_fee

router = APIRouter(prefix="/api/pricing", tags=["Pricing Rules"])


def _rule_dict(r: PricingRule) -> dict:
    return {
        "id": r.id,
        "name": r.name,
        "vehicle_type": r.vehicle_type,
        "pricing_mode": r.pricing_mode,
        "base_price": r.base_price,
        "hourly_price": r.hourly_price,
        "first_hours_included": r.first_hours_included,
        "overnight_price": r.overnight_price,
        "daily_price": r.daily_price,
        "max_daily_price": r.max_daily_price,
        "rounding_rule": r.rounding_rule,
        "grace_period_minutes": r.grace_period_minutes,
        "is_default": r.is_default,
        "is_active": r.is_active,
        "description": r.description,
        "created_at": r.created_at,
        "updated_at": r.updated_at,
    }


@router.get("")
def list_pricing_rules(
    vehicle_type: Optional[str] = Query(None),
    active_only: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(PricingRule)
    if vehicle_type:
        q = q.filter(PricingRule.vehicle_type == vehicle_type.upper())
    if active_only:
        q = q.filter(PricingRule.is_active == True)
    rules = q.order_by(PricingRule.vehicle_type.asc(), PricingRule.is_default.desc(), PricingRule.id.asc()).all()
    return {"items": [_rule_dict(r) for r in rules]}


@router.post("", status_code=201)
def create_pricing_rule(
    payload: PricingRuleCreate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    vtype = payload.vehicle_type.upper()
    if payload.is_default:
        db.query(PricingRule).filter(PricingRule.vehicle_type == vtype).update({"is_default": False})

    rule = PricingRule(
        name=payload.name.strip(),
        vehicle_type=vtype,
        pricing_mode=payload.pricing_mode.upper(),
        base_price=payload.base_price,
        hourly_price=payload.hourly_price,
        first_hours_included=payload.first_hours_included,
        overnight_price=payload.overnight_price,
        daily_price=payload.daily_price,
        max_daily_price=payload.max_daily_price,
        rounding_rule=payload.rounding_rule.upper(),
        grace_period_minutes=payload.grace_period_minutes,
        is_default=payload.is_default,
        is_active=payload.is_active,
        description=payload.description,
    )
    db.add(rule)
    db.flush()
    log_audit(
        db,
        "CREATE_PRICING_RULE",
        current_user,
        "PricingRule",
        rule.id,
        {"name": rule.name, "vehicle_type": vtype},
        get_client_ip(request),
    )
    db.commit()
    db.refresh(rule)
    return _rule_dict(rule)


@router.put("/{rule_id}")
def update_pricing_rule(
    rule_id: int,
    payload: PricingRuleUpdate,
    request: Request,
    current_user: User = Depends(require_roles(["ADMIN", "MANAGER"])),
    db: Session = Depends(get_db),
):
    rule = db.query(PricingRule).filter(PricingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Không tìm thấy quy tắc giá.")

    if payload.is_default is True:
        db.query(PricingRule).filter(
            PricingRule.vehicle_type == rule.vehicle_type, PricingRule.id != rule.id
        ).update({"is_default": False})

    for field in (
        "name",
        "pricing_mode",
        "base_price",
        "hourly_price",
        "first_hours_included",
        "overnight_price",
        "daily_price",
        "max_daily_price",
        "rounding_rule",
        "grace_period_minutes",
        "is_default",
        "is_active",
        "description",
    ):
        val = getattr(payload, field)
        if val is not None:
            if field in ("pricing_mode", "rounding_rule"):
                val = val.upper()
            setattr(rule, field, val)

    log_audit(
        db,
        "UPDATE_PRICING_RULE",
        current_user,
        "PricingRule",
        rule.id,
        {"name": rule.name, "base_price": rule.base_price, "hourly_price": rule.hourly_price},
        get_client_ip(request),
    )
    db.commit()
    db.refresh(rule)
    return _rule_dict(rule)


@router.get("/simulate")
def simulate_fee(
    rule_id: int = Query(...),
    duration_minutes: int = Query(..., ge=1, le=43200),
    discount_amount: float = Query(0.0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rule = db.query(PricingRule).filter(PricingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Không tìm thấy quy tắc giá.")
    now = datetime.now(timezone.utc)
    entry = now - timedelta(minutes=duration_minutes)
    dur, calc, final, breakdown = calculate_parking_fee(entry, now, rule, discount_amount)
    return {
        "duration_minutes": dur,
        "calculated_fee": calc,
        "final_fee": final,
        "breakdown": breakdown,
    }

