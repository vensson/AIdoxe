import csv
import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.entities import ParkingSession, ParkingSpot, Payment, User

router = APIRouter(tags=["Dashboard & Reports"])

VN_OFFSET = timezone(timedelta(hours=7))


def _to_vn_date(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(VN_OFFSET).strftime("%Y-%m-%d")


def _to_vn_hour(dt: datetime) -> int:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(VN_OFFSET).hour


@router.get("/api/dashboard/summary")
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    spots = db.query(ParkingSpot).filter(ParkingSpot.is_active == True).all()
    total_spots = len(spots)
    occupied_spots = sum(1 for s in spots if s.status == "OCCUPIED")
    available_spots = sum(1 for s in spots if s.status == "AVAILABLE")
    maintenance_spots = sum(1 for s in spots if s.status == "MAINTENANCE")
    occupancy_rate = round((occupied_spots / total_spots * 100), 1) if total_spots > 0 else 0.0

    active_sessions_count = db.query(ParkingSession).filter(ParkingSession.status == "ACTIVE").count()

    now_vn = datetime.now(VN_OFFSET)
    today_str = now_vn.strftime("%Y-%m-%d")
    month_prefix = now_vn.strftime("%Y-%m")

    all_sessions = db.query(ParkingSession).all()
    entries_today = sum(1 for s in all_sessions if s.entry_time and _to_vn_date(s.entry_time) == today_str)
    exits_today = sum(1 for s in all_sessions if s.exit_time and _to_vn_date(s.exit_time) == today_str)

    paid_payments = db.query(Payment).filter(Payment.payment_status == "PAID").all()
    revenue_today = sum(
        float(p.net_amount or 0)
        for p in paid_payments
        if p.paid_at and _to_vn_date(p.paid_at) == today_str
    )
    revenue_month = sum(
        float(p.net_amount or 0)
        for p in paid_payments
        if p.paid_at and _to_vn_date(p.paid_at).startswith(month_prefix)
    )

    recent_sessions = (
        db.query(ParkingSession)
        .order_by(ParkingSession.updated_at.desc())
        .limit(8)
        .all()
    )
    recent_activities = [
        {
            "id": s.id,
            "session_code": s.session_code,
            "plate_number": s.plate_number,
            "vehicle_type": s.vehicle_type,
            "status": s.status,
            "entry_time": s.entry_time,
            "exit_time": s.exit_time,
            "final_fee": s.final_fee,
            "payment_status": s.payment_status,
            "is_demo": s.is_demo,
        }
        for s in recent_sessions
    ]

    return {
        "total_spots": total_spots,
        "occupied_spots": occupied_spots,
        "available_spots": available_spots,
        "maintenance_spots": maintenance_spots,
        "occupancy_rate": occupancy_rate,
        "active_vehicles": active_sessions_count,
        "entries_today": entries_today,
        "exits_today": exits_today,
        "revenue_today": revenue_today,
        "revenue_month": revenue_month,
        "recent_activities": recent_activities,
    }


@router.get("/api/dashboard/charts")
def dashboard_charts(
    days: int = Query(7, ge=3, le=30),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now_vn = datetime.now(VN_OFFSET)
    date_keys = [(now_vn - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days - 1, -1, -1)]

    rev_by_day = defaultdict(float)
    entries_by_day = defaultdict(int)
    exits_by_day = defaultdict(int)
    hour_counts = defaultdict(int)
    vtype_counts = defaultdict(int)

    sessions = db.query(ParkingSession).all()
    for s in sessions:
        vtype_counts[s.vehicle_type] += 1
        if s.entry_time:
            d = _to_vn_date(s.entry_time)
            if d in date_keys:
                entries_by_day[d] += 1
            hour_counts[_to_vn_hour(s.entry_time)] += 1
        if s.exit_time:
            d_out = _to_vn_date(s.exit_time)
            if d_out in date_keys:
                exits_by_day[d_out] += 1

    payments = db.query(Payment).filter(Payment.payment_status == "PAID").all()
    for p in payments:
        if p.paid_at:
            d = _to_vn_date(p.paid_at)
            if d in date_keys:
                rev_by_day[d] += float(p.net_amount or 0)

    daily_revenue = [
        {"date": d[5:], "full_date": d, "revenue": round(rev_by_day[d], 0)}
        for d in date_keys
    ]
    daily_traffic = [
        {"date": d[5:], "full_date": d, "entries": entries_by_day[d], "exits": exits_by_day[d]}
        for d in date_keys
    ]
    vehicle_ratio = [
        {"name": "Xe máy", "key": "MOTORBIKE", "value": vtype_counts.get("MOTORBIKE", 0)},
        {"name": "Ô tô", "key": "CAR", "value": vtype_counts.get("CAR", 0)},
    ]
    peak_hours = [
        {"hour": f"{h:02d}:00", "count": hour_counts.get(h, 0)}
        for h in range(6, 23)
    ]

    spots = db.query(ParkingSpot).filter(ParkingSpot.is_active == True).all()
    spot_status = [
        {"name": "Còn trống", "value": sum(1 for s in spots if s.status == "AVAILABLE")},
        {"name": "Đang sử dụng", "value": sum(1 for s in spots if s.status == "OCCUPIED")},
        {"name": "Bảo trì", "value": sum(1 for s in spots if s.status == "MAINTENANCE")},
    ]

    return {
        "daily_revenue": daily_revenue,
        "daily_traffic": daily_traffic,
        "vehicle_ratio": vehicle_ratio,
        "peak_hours": peak_hours,
        "spot_status": spot_status,
    }


@router.get("/api/reports/overview")
def reports_overview(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    sessions = db.query(ParkingSession).filter(ParkingSession.entry_time >= since).all()
    payments = (
        db.query(Payment)
        .filter(Payment.payment_status == "PAID", Payment.paid_at >= since)
        .all()
    )

    total_sessions = len(sessions)
    completed = [s for s in sessions if s.status == "COMPLETED"]
    avg_duration = (
        round(sum(s.duration_minutes or 0 for s in completed) / len(completed), 1)
        if completed
        else 0.0
    )
    total_revenue = round(sum(float(p.net_amount or 0) for p in payments), 0)

    by_vehicle = {}
    for vtype in ("MOTORBIKE", "CAR"):
        vs = [s for s in sessions if s.vehicle_type == vtype]
        v_ids = {s.id for s in vs}
        v_rev = sum(float(p.net_amount or 0) for p in payments if p.session_id in v_ids)
        by_vehicle[vtype] = {
            "count": len(vs),
            "revenue": round(v_rev, 0),
        }

    by_method = defaultdict(float)
    for p in payments:
        by_method[p.payment_method] += float(p.net_amount or 0)

    hour_counts = defaultdict(int)
    for s in sessions:
        if s.entry_time:
            hour_counts[_to_vn_hour(s.entry_time)] += 1
    peak_hour = max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else None

    spots = db.query(ParkingSpot).filter(ParkingSpot.is_active == True).all()
    occ = round(sum(1 for s in spots if s.status == "OCCUPIED") / len(spots) * 100, 1) if spots else 0.0

    return {
        "days": days,
        "total_revenue": total_revenue,
        "total_sessions": total_sessions,
        "completed_sessions": len(completed),
        "active_sessions": sum(1 for s in sessions if s.status == "ACTIVE"),
        "avg_duration_minutes": avg_duration,
        "current_occupancy_rate": occ,
        "peak_hour": f"{peak_hour:02d}:00 - {peak_hour + 1:02d}:00" if peak_hour is not None else "Chưa có dữ liệu",
        "by_vehicle_type": by_vehicle,
        "by_payment_method": {
            "CASH": round(by_method.get("CASH", 0.0), 0),
            "BANK_TRANSFER": round(by_method.get("BANK_TRANSFER", 0.0), 0),
            "WAIVED": round(by_method.get("WAIVED", 0.0), 0),
        },
    }


@router.get("/api/reports/export")
def export_report_csv(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    payments = (
        db.query(Payment)
        .filter(Payment.payment_status == "PAID", Payment.paid_at >= since)
        .order_by(Payment.paid_at.desc())
        .all()
    )
    sess_map = {s.id: s for s in db.query(ParkingSession).all()}

    buf = io.StringIO()
    buf.write("\ufeff")
    writer = csv.writer(buf)
    writer.writerow(
        ["Mã biên nhận", "Mã phiên", "Biển số", "Loại xe", "Thời gian thanh toán", "Phương thức", "Phí gốc", "Giảm giá", "Thực thu (VNĐ)"]
    )
    for p in payments:
        s = sess_map.get(p.session_id)
        writer.writerow(
            [
                p.receipt_code,
                s.session_code if s else "",
                s.plate_number if s else "",
                ("Xe máy" if s.vehicle_type == "MOTORBIKE" else "Ô tô") if s else "",
                p.paid_at.isoformat() if p.paid_at else "",
                p.payment_method,
                int(p.amount or 0),
                int(p.discount_amount or 0),
                int(p.net_amount or 0),
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename=bao_cao_doanh_thu_{days}ngay.csv"},
    )

