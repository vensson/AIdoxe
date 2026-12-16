import json
import math
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.entities import PricingRule


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_active_pricing_rule(
    db: Session, vehicle_type: str, rule_id: Optional[int] = None
) -> Optional[PricingRule]:
    if rule_id is not None:
        rule = db.query(PricingRule).filter(PricingRule.id == rule_id, PricingRule.is_active == True).first()
        if rule:
            return rule
    rule = (
        db.query(PricingRule)
        .filter(
            PricingRule.vehicle_type == vehicle_type,
            PricingRule.is_active == True,
            PricingRule.is_default == True,
        )
        .first()
    )
    if rule:
        return rule
    return (
        db.query(PricingRule)
        .filter(PricingRule.vehicle_type == vehicle_type, PricingRule.is_active == True)
        .order_by(PricingRule.id.asc())
        .first()
    )


def build_pricing_snapshot(rule: PricingRule) -> Dict[str, Any]:
    return {
        "id": rule.id,
        "name": rule.name,
        "vehicle_type": rule.vehicle_type,
        "pricing_mode": rule.pricing_mode,
        "base_price": rule.base_price,
        "hourly_price": rule.hourly_price,
        "first_hours_included": rule.first_hours_included,
        "overnight_price": rule.overnight_price,
        "daily_price": rule.daily_price,
        "max_daily_price": rule.max_daily_price,
        "rounding_rule": rule.rounding_rule,
        "grace_period_minutes": rule.grace_period_minutes,
    }


def calculate_parking_fee(
    entry_time: datetime,
    exit_time: datetime,
    rule: PricingRule,
    discount_amount: float = 0.0,
) -> Tuple[int, float, float, Dict[str, Any]]:
    """
    Tính thời gian gửi (phút), phí gốc, phí sau giảm giá và chi tiết tính toán.
    """
    t_in = ensure_utc(entry_time)
    t_out = ensure_utc(exit_time)
    delta_seconds = max(0, int((t_out - t_in).total_seconds()))
    duration_minutes = max(1, math.ceil(delta_seconds / 60)) if delta_seconds > 0 else 0

    snapshot = build_pricing_snapshot(rule)

    # Trong thời gian miễn phí (grace period)
    if rule.grace_period_minutes > 0 and duration_minutes <= rule.grace_period_minutes:
        breakdown = {
            "rule": snapshot,
            "duration_minutes": duration_minutes,
            "grace_period_applied": True,
            "calculated_fee": 0.0,
            "discount_amount": 0.0,
            "final_fee": 0.0,
        }
        return duration_minutes, 0.0, 0.0, breakdown

    mode = (rule.pricing_mode or "HOURLY").upper()
    fee = 0.0

    if mode == "PER_TURN":
        fee = float(rule.base_price)
        if rule.overnight_price > 0 and duration_minutes > 12 * 60:
            nights = max(1, math.ceil((duration_minutes - 12 * 60) / (24 * 60)))
            fee += nights * float(rule.overnight_price)
    elif mode == "DAILY":
        days = max(1, math.ceil(duration_minutes / (24 * 60)))
        fee = days * float(rule.daily_price or rule.base_price)
    elif mode == "OVERNIGHT":
        nights = max(1, math.ceil(duration_minutes / (12 * 60)))
        fee = nights * float(rule.overnight_price or rule.base_price)
    else:
        # HOURLY (mặc định)
        rounding = (rule.rounding_rule or "CEIL_HOUR").upper()
        if rounding == "CEIL_30MIN":
            billable_hours = math.ceil(duration_minutes / 30) * 0.5
        elif rounding == "EXACT_MINUTE":
            billable_hours = duration_minutes / 60.0
        else:
            billable_hours = float(max(1, math.ceil(duration_minutes / 60)))

        included = max(0, int(rule.first_hours_included or 0))
        extra_hours = max(0.0, billable_hours - included)
        raw_fee = float(rule.base_price) + extra_hours * float(rule.hourly_price)

        # Áp dụng trần giá theo ngày nếu có
        if rule.max_daily_price and rule.max_daily_price > 0:
            full_days = duration_minutes // (24 * 60)
            rem_minutes = duration_minutes % (24 * 60)
            if full_days >= 1:
                rem_hours = math.ceil(rem_minutes / 60) if rem_minutes > 0 else 0
                rem_fee = min(
                    float(rule.max_daily_price),
                    float(rule.hourly_price) * rem_hours if rem_hours > 0 else 0.0,
                )
                fee = full_days * float(rule.max_daily_price) + rem_fee
            else:
                fee = min(raw_fee, float(rule.max_daily_price))
        else:
            fee = raw_fee

    # Làm tròn đến 1.000 VNĐ cho giao dịch thực tế nếu có phần lẻ thập phân
    calculated_fee = round(max(0.0, fee), 0)
    valid_discount = min(calculated_fee, max(0.0, float(discount_amount or 0.0)))
    final_fee = round(max(0.0, calculated_fee - valid_discount), 0)

    breakdown = {
        "rule": snapshot,
        "duration_minutes": duration_minutes,
        "grace_period_applied": False,
        "calculated_fee": calculated_fee,
        "discount_amount": valid_discount,
        "final_fee": final_fee,
    }
    return duration_minutes, calculated_fee, final_fee, breakdown


def serialize_pricing_snapshot(breakdown: Dict[str, Any]) -> str:
    return json.dumps(breakdown, ensure_ascii=False)

