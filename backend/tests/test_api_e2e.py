import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import httpx
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.seed import seed_core_data
from app.db.session import get_db
from app.main import app
from app.models.entities import PricingRule
from app.services.pricing_service import calculate_parking_fee

TEST_DB_PATH = Path("D:/SmartParkingSystem/.temp/test_smartparking_e2e.db")


class SyncASGIClient:
    """Lightweight sync wrapper over httpx.AsyncClient + ASGITransport (no BlockingPortal issues on Windows)."""

    def __init__(self, asgi_app):
        self._app = asgi_app

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        async def _call():
            transport = httpx.ASGITransport(app=self._app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
                return await ac.request(method, url, **kwargs)

        return asyncio.run(_call())

    def get(self, url: str, **kwargs) -> httpx.Response:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> httpx.Response:
        return self.request("PUT", url, **kwargs)


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    TEST_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(
        f"sqlite:///{TEST_DB_PATH.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSessionLocal()
    seed_core_data(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    yield SyncASGIClient(app)
    app.dependency_overrides.clear()
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def _auth_header(client: SyncASGIClient, username: str, password: str) -> dict:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_check(client: SyncASGIClient):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["ai_models_present"] is True


def test_auth_and_rbac(client: SyncASGIClient):
    # Invalid password rejected
    bad = client.post("/api/auth/login", json={"username": "admin", "password": "wrong"})
    assert bad.status_code == 401

    # Unauthenticated blocked
    unauth = client.get("/api/dashboard/summary")
    assert unauth.status_code == 401

    # Staff cannot access admin-only /api/users
    staff_hdr = _auth_header(client, "staff", "Staff@123")
    forbidden = client.get("/api/users", headers=staff_hdr)
    assert forbidden.status_code == 403

    # Admin can access /api/users
    admin_hdr = _auth_header(client, "admin", "Admin@123")
    ok = client.get("/api/users", headers=admin_hdr)
    assert ok.status_code == 200
    assert ok.json()["total"] >= 3


def test_vehicles_crud_and_duplicate_check(client: SyncASGIClient):
    hdr = _auth_header(client, "admin", "Admin@123")
    r1 = client.post(
        "/api/vehicles",
        json={"plate_number": "29H1-777.88", "vehicle_type": "MOTORBIKE", "owner_name": "Test Owner"},
        headers=hdr,
    )
    assert r1.status_code == 201
    vid = r1.json()["id"]

    # Duplicate normalized plate rejected
    r2 = client.post(
        "/api/vehicles",
        json={"plate_number": "29h177788", "vehicle_type": "MOTORBIKE"},
        headers=hdr,
    )
    assert r2.status_code == 409

    # Update vehicle
    r3 = client.put(f"/api/vehicles/{vid}", json={"color": "Xanh"}, headers=hdr)
    assert r3.status_code == 200
    assert r3.json()["color"] == "Xanh"


def test_pricing_calculation_logic():
    rule = PricingRule(
        id=1,
        name="Xe máy theo giờ",
        vehicle_type="MOTORBIKE",
        pricing_mode="HOURLY",
        base_price=5000,
        hourly_price=3000,
        first_hours_included=2,
        overnight_price=15000,
        daily_price=25000,
        max_daily_price=25000,
        rounding_rule="CEIL_HOUR",
        grace_period_minutes=15,
        is_default=True,
        is_active=True,
    )
    now = datetime.now(timezone.utc)
    # Within grace period (10 min -> 0 VND)
    dur, calc, final, _ = calculate_parking_fee(now - timedelta(minutes=10), now, rule)
    assert dur == 10 and calc == 0 and final == 0

    # 3 hours 10 minutes -> ceil 4h -> base 5000 + (4-2)*3000 = 11000
    dur2, calc2, final2, _ = calculate_parking_fee(now - timedelta(minutes=190), now, rule, discount_amount=1000)
    assert dur2 == 190 and calc2 == 11000 and final2 == 10000


def test_full_e2e_entry_exit_payment_dashboard(client: SyncASGIClient):
    hdr = _auth_header(client, "staff", "Staff@123")

    # 1. Check available spots
    spots_res = client.get("/api/parking/spots/available?vehicle_type=CAR", headers=hdr)
    assert spots_res.status_code == 200
    assert spots_res.json()["total"] > 0
    chosen_spot = spots_res.json()["items"][0]

    # 2. Vehicle Entry
    entry_res = client.post(
        "/api/sessions/entry",
        json={
            "plate_number": "30A-999.99",
            "vehicle_type": "CAR",
            "spot_id": chosen_spot["id"],
            "owner_name": "E2E Driver",
        },
        headers=hdr,
    )
    assert entry_res.status_code == 201, entry_res.text
    sess = entry_res.json()
    assert sess["status"] == "ACTIVE"
    assert sess["spot_id"] == chosen_spot["id"]

    # 3. Duplicate active session for same plate blocked
    dup_entry = client.post(
        "/api/sessions/entry",
        json={"plate_number": "30A99999", "vehicle_type": "CAR"},
        headers=hdr,
    )
    assert dup_entry.status_code == 409

    # 4. Same occupied spot blocked for another car
    dup_spot = client.post(
        "/api/sessions/entry",
        json={"plate_number": "30A-111.22", "vehicle_type": "CAR", "spot_id": chosen_spot["id"]},
        headers=hdr,
    )
    assert dup_spot.status_code == 409

    # 5. Exit Preview
    prev_res = client.post(
        "/api/sessions/exit/preview",
        json={"plate_number": "30A-999.99"},
        headers=hdr,
    )
    assert prev_res.status_code == 200
    assert prev_res.json()["session"]["id"] == sess["id"]

    # 6. Confirm Exit & Payment
    exit_res = client.post(
        "/api/sessions/exit/confirm",
        json={
            "session_id": sess["id"],
            "payment_method": "CASH",
            "payment_status": "PAID",
            "reference_note": "E2E test payment",
        },
        headers=hdr,
    )
    assert exit_res.status_code == 200, exit_res.text
    assert exit_res.json()["session"]["status"] == "COMPLETED"
    assert exit_res.json()["payment"]["payment_status"] == "PAID"

    # 7. Double checkout prevented
    double_exit = client.post(
        "/api/sessions/exit/confirm",
        json={"session_id": sess["id"], "payment_method": "CASH", "payment_status": "PAID"},
        headers=hdr,
    )
    assert double_exit.status_code == 409

    # 8. Duplicate payment prevented
    dup_pay = client.post(
        "/api/payments",
        json={"session_id": sess["id"], "payment_method": "CASH"},
        headers=hdr,
    )
    assert dup_pay.status_code == 409

    # 9. Dashboard & Reports reflect real data
    dash = client.get("/api/dashboard/summary", headers=hdr)
    assert dash.status_code == 200
    assert dash.json()["entries_today"] >= 1
    assert dash.json()["exits_today"] >= 1

    rep = client.get("/api/reports/overview?days=7", headers=hdr)
    assert rep.status_code == 200
    assert rep.json()["completed_sessions"] >= 1

    csv_res = client.get("/api/sessions/export/csv", headers=hdr)
    assert csv_res.status_code == 200
    assert "30A-999.99" in csv_res.text
