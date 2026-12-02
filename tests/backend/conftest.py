from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import hash_password, rate_limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Account, Customer, RiskConfigVersion, RiskRule, Transaction, User, UserRole  # noqa: E402
from app.services.risk_engine import DEFAULT_RULES_SEED  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from decimal import Decimal  # noqa: E402
import json  # noqa: E402


@pytest.fixture()
def test_db(tmp_path):
    db_file = tmp_path / "test_finguard.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        # Seed users
        users = [
            User(
                email="admin@finguard.in",
                full_name="Test Admin",
                password_hash=hash_password("AdminPass!123"),
                role=UserRole.ADMIN.value,
                is_active=True,
                is_demo=False,
            ),
            User(
                email="analyst.demo@finguard.in",
                full_name="Demo Analyst",
                password_hash=hash_password("DemoAnalyst@2026"),
                role=UserRole.ANALYST.value,
                is_active=True,
                is_demo=True,
            ),
            User(
                email="auditor.demo@finguard.in",
                full_name="Demo Auditor",
                password_hash=hash_password("DemoAuditor@2026"),
                role=UserRole.AUDITOR.value,
                is_active=True,
                is_demo=True,
            ),
            User(
                email="admin.demo@finguard.in",
                full_name="Demo Admin",
                password_hash=hash_password("DemoAdmin@2026"),
                role=UserRole.ADMIN.value,
                is_active=True,
                is_demo=True,
            ),
        ]
        db.add_all(users)
        db.flush()

        db.add(
            RiskConfigVersion(
                version_tag="v1.0.0",
                alert_threshold=60,
                description="Test config",
                created_by_user_id=users[0].id,
                is_active=True,
            )
        )
        for r in DEFAULT_RULES_SEED:
            db.add(
                RiskRule(
                    rule_code=r["rule_code"],
                    name=r["name"],
                    description=r["description"],
                    weight=r["weight"],
                    threshold_config_json=json.dumps(r["threshold_config"]),
                    is_enabled=True,
                    version_tag="v1.0.0",
                )
            )

        cust = Customer(
            customer_code="CUST-0001",
            full_name="Aarav Sharma",
            email="aarav.sharma@synthetic.example",
            phone_masked="+91-98XXXXXX11",
            city="Mumbai",
            country="India",
            home_lat=Decimal("19.076000"),
            home_lon=Decimal("72.877700"),
            segment="Salaried",
            risk_tier="LOW",
            known_devices_json=json.dumps(["DEV-0001-HOME"]),
            typical_monthly_income=Decimal("120000.00"),
        )
        db.add(cust)
        db.flush()

        acc = Account(
            account_number_masked="XXXX-XXXX-1001",
            customer_id=cust.id,
            account_type="SAVINGS",
            balance=Decimal("250000.00"),
            currency="INR",
            status="ACTIVE",
        )
        db.add(acc)
        db.flush()

        # Baseline normal history
        for idx in range(1, 5):
            db.add(
                Transaction(
                    transaction_ref=f"TXN-BASE-{idx:04d}",
                    customer_id=cust.id,
                    account_id=acc.id,
                    amount=Decimal("2000.00"),
                    currency="INR",
                    transaction_type="PURCHASE",
                    channel="UPI",
                    merchant_name="BigBasket Fresh",
                    merchant_category="Retail & Groceries",
                    city="Mumbai",
                    country="India",
                    latitude=Decimal("19.076000"),
                    longitude=Decimal("72.877700"),
                    device_id="DEV-0001-HOME",
                    status="SUCCESS",
                    occurred_at=datetime(2026, 11, 20 + idx, 10, 0, tzinfo=timezone.utc),
                )
            )
        db.commit()
        yield TestingSessionLocal
    finally:
        db.close()
        engine.dispose()


@pytest.fixture()
def client(test_db):
    rate_limiter.reset()

    def _override_get_db():
        session = test_db()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
