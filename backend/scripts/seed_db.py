import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
from pathlib import Path
import random
import sys
from typing import Any, Dict, List, Tuple
from zoneinfo import ZoneInfo

from faker import Faker
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import (  # noqa: E402
    Account,
    AlertStatus,
    AuditLog,
    Customer,
    FraudAlert,
    InvestigationNote,
    RiskAssessment,
    RiskConfigVersion,
    RiskFactor,
    RiskRule,
    Transaction,
    User,
    UserRole,
)
from app.services.ml_engine import (  # noqa: E402
    score_batch_ml,
    train_and_evaluate_isolation_forest,
)
from app.services.risk_engine import (  # noqa: E402
    DEFAULT_RULES_SEED,
    CandidateTxContext,
    HistoricalTxSnapshot,
    evaluate_transaction_rules,
)

IST = ZoneInfo("Asia/Kolkata")
ANCHOR_UTC = datetime(2026, 12, 1, 18, 0, 0, tzinfo=timezone.utc)

INDIAN_CITIES: List[Tuple[str, float, float]] = [
    ("Mumbai", 19.0760, 72.8777),
    ("Delhi", 28.7041, 77.1025),
    ("Bengaluru", 12.9716, 77.5946),
    ("Hyderabad", 17.3850, 78.4867),
    ("Chennai", 13.0827, 80.2707),
    ("Pune", 18.5204, 73.8567),
    ("Kolkata", 22.5726, 88.3639),
    ("Ahmedabad", 23.0225, 72.5714),
    ("Jaipur", 26.9124, 75.7873),
    ("Kochi", 9.9312, 76.2673),
    ("Chandigarh", 30.7333, 76.7794),
    ("Lucknow", 26.8467, 80.9462),
    ("Surat", 21.1702, 72.8311),
    ("Indore", 22.7196, 75.8577),
    ("Nagpur", 21.1458, 79.0882),
]

FOREIGN_CITIES: List[Tuple[str, str, float, float]] = [
    ("Dubai", "UAE", 25.2048, 55.2708),
    ("Singapore", "Singapore", 1.3521, 103.8198),
    ("London", "UK", 51.5072, -0.1276),
]

CHANNELS = ["UPI", "DEBIT_CARD", "CREDIT_CARD", "ATM_WITHDRAWAL", "IMPS", "NEFT", "ONLINE_BANKING"]
CHANNEL_WEIGHTS = [0.42, 0.18, 0.14, 0.08, 0.08, 0.04, 0.06]

NORMAL_MERCHANTS: Dict[str, List[str]] = {
    "Retail & Groceries": ["BigBasket Fresh", "DMart Ready", "Reliance Smart", "Blinkit Mart", "Spencer's Retail"],
    "Food & Dining": ["Swiggy Foods", "Zomato Dining", "Haldiram's", "Third Wave Coffee", "Barbeque Nation"],
    "Utilities & Telecom": ["Airtel Payments", "JioFiber Recharge", "Tata Power", "BESCOM BillPay", "Mahanagar Gas"],
    "Travel & Transit": ["IRCTC Rail", "IndiGo Airlines", "Uber India", "Metro SmartCard", "MakeMyTrip"],
    "Healthcare & Pharmacy": ["Apollo Pharmacy", "Pharmeasy", "1mg Health", "Manipal Diagnostics"],
    "Electronics & Apparel": ["Croma Electronics", "Tata CLiQ", "Myntra Fashion", "Nykaa Retail"],
    "Fuel & Transport": ["IndianOil Fuel", "HPCL Petrol", "BPCL SmartDrive"],
    "Peer & Family Transfer": ["UPI P2P Contact", "NEFT Beneficiary", "IMPS Family Transfer"],
}

HIGH_RISK_MERCHANTS: Dict[str, List[str]] = {
    "Crypto & Digital Assets": ["Vortex CoinX", "Apex Digital Exchange", "BitBridge P2P"],
    "Luxury Jewellery": ["Aurelia Bullion", "Royal Diamond House", "Zaveri Gold Exports"],
    "Gambling & Betting": ["AcePlay Offshore", "LuckySpin Gaming", "BetArena International"],
    "Cross-Border Remittance": ["GlobalWire Remit", "SwiftPay Offshore", "Horizon FX Transfer"],
}


def seed_users_and_rules(db) -> Tuple[User, User, Dict[str, Dict[str, Any]], int]:
    settings = get_settings()

    user_specs = [
        ("admin@finguard.in", "Arjun Mehta (System Admin)", UserRole.ADMIN.value, settings.SEED_DEFAULT_ADMIN_PASSWORD, False),
        ("analyst.demo@finguard.in", "Priya Nair (Demo Risk Analyst)", UserRole.ANALYST.value, settings.DEMO_ANALYST_PASSWORD, True),
        ("auditor.demo@finguard.in", "Rohan Kulkarni (Demo Auditor)", UserRole.AUDITOR.value, settings.DEMO_AUDITOR_PASSWORD, True),
        ("admin.demo@finguard.in", "Vikram Rao (Demo Admin Preview)", UserRole.ADMIN.value, settings.DEMO_ADMIN_PASSWORD, True),
    ]

    users_by_email: Dict[str, User] = {}
    for email, name, role, pwd, is_demo in user_specs:
        existing = db.query(User).filter(User.email == email).first()
        if not existing:
            u = User(
                email=email,
                full_name=name,
                password_hash=hash_password(pwd),
                role=role,
                is_active=True,
                is_demo=is_demo,
            )
            db.add(u)
            db.flush()
            users_by_email[email] = u
        else:
            users_by_email[email] = existing

    if db.query(RiskConfigVersion).count() == 0:
        db.add(
            RiskConfigVersion(
                version_tag="v1.0.0",
                alert_threshold=settings.DEFAULT_ALERT_THRESHOLD,
                description="Initial calibrated FinGuard heuristic rule configuration v1.0.0",
                created_by_user_id=users_by_email["admin@finguard.in"].id,
                is_active=True,
            )
        )

    rules_map: Dict[str, Dict[str, Any]] = {}
    for r_def in DEFAULT_RULES_SEED:
        existing_rule = db.query(RiskRule).filter(RiskRule.rule_code == r_def["rule_code"]).first()
        if not existing_rule:
            rule = RiskRule(
                rule_code=r_def["rule_code"],
                name=r_def["name"],
                description=r_def["description"],
                weight=r_def["weight"],
                threshold_config_json=json.dumps(r_def["threshold_config"]),
                is_enabled=True,
                version_tag="v1.0.0",
            )
            db.add(rule)
            rules_map[r_def["rule_code"]] = {
                "weight": r_def["weight"],
                "is_enabled": True,
                "threshold_config": r_def["threshold_config"],
            }
        else:
            rules_map[existing_rule.rule_code] = {
                "weight": existing_rule.weight,
                "is_enabled": existing_rule.is_enabled,
                "threshold_config": json.loads(existing_rule.threshold_config_json or "{}"),
            }

    db.commit()
    return (
        users_by_email["admin@finguard.in"],
        users_by_email["analyst.demo@finguard.in"],
        rules_map,
        settings.DEFAULT_ALERT_THRESHOLD,
    )


def run_seed(force_reset: bool = False) -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if force_reset:
            for tbl in [
                InvestigationNote,
                FraudAlert,
                RiskFactor,
                RiskAssessment,
                Transaction,
                Account,
                Customer,
                AuditLog,
                RiskRule,
                RiskConfigVersion,
                User,
            ]:
                db.query(tbl).delete()
            db.commit()

        admin_user, demo_analyst, rules_map, alert_threshold = seed_users_and_rules(db)

        existing_tx_count = db.query(Transaction).count()
        if existing_tx_count >= 10000 and not force_reset:
            print(f"Database already seeded ({existing_tx_count} transactions). Skipping synthetic regeneration.")
            return

        rng = random.Random(42)
        np_rng = np.random.default_rng(42)
        fake = Faker("en_IN")
        Faker.seed(42)

        num_customers = 520
        customers: List[Customer] = []
        customer_profiles: List[Dict[str, Any]] = []
        accounts: List[Account] = []

        segments = ["Retail", "Salaried", "HNI", "SME"]
        seg_weights = [0.45, 0.35, 0.10, 0.10]

        for idx in range(1, num_customers + 1):
            city, lat, lon = rng.choice(INDIAN_CITIES)
            segment = rng.choices(segments, weights=seg_weights, k=1)[0]
            if segment == "HNI":
                income = round(rng.uniform(250000, 900000), 2)
                mean_spend = rng.uniform(8500, 28000)
            elif segment == "SME":
                income = round(rng.uniform(150000, 500000), 2)
                mean_spend = rng.uniform(6000, 22000)
            elif segment == "Salaried":
                income = round(rng.uniform(55000, 180000), 2)
                mean_spend = rng.uniform(1800, 6500)
            else:
                income = round(rng.uniform(25000, 95000), 2)
                mean_spend = rng.uniform(800, 3800)

            dev_1 = f"DEV-{idx:04d}-A{rng.randint(10, 99)}"
            known_devs = [dev_1]
            if rng.random() < 0.35:
                known_devs.append(f"DEV-{idx:04d}-B{rng.randint(10, 99)}")

            first_name = fake.first_name()
            last_name = fake.last_name()
            full_name = f"{first_name} {last_name}"
            email = f"{first_name.lower()}.{last_name.lower()}.{idx}@synthetic-bank.example"
            phone_masked = f"+91-9{rng.randint(1,9)}XXXXXX{rng.randint(10,99)}"

            cust = Customer(
                customer_code=f"CUST-{idx:04d}",
                full_name=full_name,
                email=email,
                phone_masked=phone_masked,
                city=city,
                country="India",
                home_lat=Decimal(f"{lat:.6f}"),
                home_lon=Decimal(f"{lon:.6f}"),
                segment=segment,
                risk_tier="LOW",
                known_devices_json=json.dumps(known_devs),
                typical_monthly_income=Decimal(f"{income:.2f}"),
                created_at=ANCHOR_UTC - timedelta(days=rng.randint(120, 720)),
            )
            customers.append(cust)
            customer_profiles.append(
                {
                    "city": city,
                    "lat": lat,
                    "lon": lon,
                    "mean_spend": mean_spend,
                    "known_devs": known_devs,
                    "segment": segment,
                }
            )

        db.add_all(customers)
        db.flush()

        cust_accounts_map: Dict[int, List[Account]] = defaultdict(list)
        acc_seq = 1000
        for cust in customers:
            acc_seq += 1
            a1 = Account(
                account_number_masked=f"XXXX-XXXX-{acc_seq:04d}",
                customer_id=cust.id,
                account_type="SAVINGS" if cust.segment != "SME" else "CURRENT",
                balance=Decimal(f"{rng.uniform(25000, 650000):.2f}"),
                currency="INR",
                status="ACTIVE",
                opened_at=cust.created_at,
            )
            accounts.append(a1)
            cust_accounts_map[cust.id].append(a1)
            if rng.random() < 0.25:
                acc_seq += 1
                a2 = Account(
                    account_number_masked=f"XXXX-XXXX-{acc_seq:04d}",
                    customer_id=cust.id,
                    account_type="CREDIT_LINE",
                    balance=Decimal(f"{rng.uniform(50000, 300000):.2f}"),
                    currency="INR",
                    status="ACTIVE",
                    opened_at=cust.created_at,
                )
                accounts.append(a2)
                cust_accounts_map[cust.id].append(a2)

        db.add_all(accounts)
        db.flush()

        # Generate ~10,150 normal transactions + ~380 injected suspicious transactions (~10,530 total)
        raw_tx_specs: List[Dict[str, Any]] = []
        start_window = ANCHOR_UTC - timedelta(days=90)

        normal_categories = list(NORMAL_MERCHANTS.keys())
        for c_idx, cust in enumerate(customers):
            prof = customer_profiles[c_idx]
            n_tx = rng.randint(15, 24)
            acc = cust_accounts_map[cust.id][0]
            for _ in range(n_tx):
                day_offset = rng.uniform(0, 89.5)
                ist_hour = rng.choices(
                    population=list(range(24)),
                    weights=[
                        1, 1, 1, 1, 1, 2, 4, 6, 8, 9, 10, 10, 9, 9, 8, 8, 9, 10, 10, 9, 7, 5, 3, 2
                    ],
                    k=1,
                )[0]
                ist_dt = (start_window + timedelta(days=int(day_offset))).astimezone(IST).replace(
                    hour=ist_hour, minute=rng.randint(0, 59), second=rng.randint(0, 59), microsecond=0
                )
                occurred_at = ist_dt.astimezone(timezone.utc)
                amount = round(float(np_rng.lognormal(mean=np.log(prof["mean_spend"]), sigma=0.52)), 2)
                amount = max(45.0, min(amount, prof["mean_spend"] * 2.4))

                channel = rng.choices(CHANNELS, weights=CHANNEL_WEIGHTS, k=1)[0]
                cat = rng.choice(normal_categories)
                merchant = rng.choice(NORMAL_MERCHANTS[cat])
                tx_type = (
                    "WITHDRAWAL"
                    if channel == "ATM_WITHDRAWAL"
                    else ("TRANSFER" if channel in {"IMPS", "NEFT"} or cat == "Peer & Family Transfer" else "PURCHASE")
                )
                status_val = "FAILED" if rng.random() < 0.015 else "SUCCESS"

                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": amount,
                        "transaction_type": tx_type,
                        "channel": channel,
                        "merchant_name": merchant,
                        "merchant_category": cat,
                        "city": prof["city"],
                        "country": "India",
                        "lat": prof["lat"] + rng.uniform(-0.03, 0.03),
                        "lon": prof["lon"] + rng.uniform(-0.03, 0.03),
                        "device_id": rng.choice(prof["known_devs"]),
                        "status": status_val,
                        "occurred_at": occurred_at,
                        "is_synthetic_fraud": False,
                        "fraud_scenario": None,
                    }
                )

        # Inject ~300 realistic multi-indicator fraud cases across 10 scenarios (~2.8%)
        fraud_cust_indices = rng.sample(range(num_customers), k=215)
        for idx_pos, c_idx in enumerate(fraud_cust_indices):
            cust = customers[c_idx]
            prof = customer_profiles[c_idx]
            acc = cust_accounts_map[cust.id][0]
            base_day = rng.uniform(10, 89.2)
            base_dt = (start_window + timedelta(days=base_day)).replace(second=0, microsecond=0)
            scenario_type = idx_pos % 10

            # Pick an unfamiliar city far from home
            far_cities = [c for c in INDIAN_CITIES if c[0] != prof["city"]]
            f_city, f_lat, f_lon = rng.choice(far_cities)
            new_dev = f"DEV-ROGUE-{rng.randint(1000, 9999)}"

            if scenario_type == 0:
                # Unusually large + unfamiliar device + high-risk category
                cat = rng.choice(list(HIGH_RISK_MERCHANTS.keys()))
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(prof["mean_spend"] * rng.uniform(5.0, 11.0), 2),
                        "transaction_type": "TRANSFER",
                        "channel": "ONLINE_BANKING",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS[cat]),
                        "merchant_category": cat,
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt,
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "UNUSUALLY_LARGE_AMOUNT",
                    }
                )
            elif scenario_type == 1:
                # Rapid velocity burst (3-4 txns in 15 mins)
                for burst_i in range(4):
                    raw_tx_specs.append(
                        {
                            "customer": cust,
                            "profile": prof,
                            "account": acc,
                            "amount": round(prof["mean_spend"] * rng.uniform(3.2, 5.5), 2),
                            "transaction_type": "PURCHASE",
                            "channel": "UPI",
                            "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Crypto & Digital Assets"]),
                            "merchant_category": "Crypto & Digital Assets",
                            "city": f_city,
                            "country": "India",
                            "lat": f_lat,
                            "lon": f_lon,
                            "device_id": new_dev,
                            "status": "SUCCESS",
                            "occurred_at": base_dt + timedelta(minutes=burst_i * 4),
                            "is_synthetic_fraud": burst_i >= 2,
                            "fraud_scenario": "RAPID_VELOCITY" if burst_i >= 2 else None,
                        }
                    )
            elif scenario_type == 2:
                # Unfamiliar foreign location + new device + high amount
                fc_name, fc_country, fc_lat, fc_lon = rng.choice(FOREIGN_CITIES)
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(45000.0, prof["mean_spend"] * 5.0), 2),
                        "transaction_type": "PURCHASE",
                        "channel": "CREDIT_CARD",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Luxury Jewellery"]),
                        "merchant_category": "Luxury Jewellery",
                        "city": fc_name,
                        "country": fc_country,
                        "lat": fc_lat,
                        "lon": fc_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt,
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "UNFAMILIAR_LOCATION",
                    }
                )
            elif scenario_type == 3:
                # New device + late night IST + large transfer
                night_dt = base_dt.astimezone(IST).replace(hour=rng.randint(1, 3), minute=rng.randint(5, 50)).astimezone(timezone.utc)
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(35000.0, prof["mean_spend"] * 4.5), 2),
                        "transaction_type": "TRANSFER",
                        "channel": "IMPS",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Cross-Border Remittance"]),
                        "merchant_category": "Cross-Border Remittance",
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": night_dt,
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "NEW_DEVICE_NIGHT_TAKEOVER",
                    }
                )
            elif scenario_type == 4:
                # Unusual night time + high-risk merchant + unfamiliar city
                night_dt = base_dt.astimezone(IST).replace(hour=2, minute=rng.randint(10, 50)).astimezone(timezone.utc)
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(40000.0, prof["mean_spend"] * 4.2), 2),
                        "transaction_type": "PURCHASE",
                        "channel": "DEBIT_CARD",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Gambling & Betting"]),
                        "merchant_category": "Gambling & Betting",
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": night_dt,
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "UNUSUAL_TIME",
                    }
                )
            elif scenario_type == 5:
                # Repeated failed attempts followed by high-value drain
                for fail_i in range(3):
                    raw_tx_specs.append(
                        {
                            "customer": cust,
                            "profile": prof,
                            "account": acc,
                            "amount": round(max(25000.0, prof["mean_spend"] * 3.8), 2),
                            "transaction_type": "PURCHASE",
                            "channel": "CREDIT_CARD",
                            "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Luxury Jewellery"]),
                            "merchant_category": "Luxury Jewellery",
                            "city": f_city,
                            "country": "India",
                            "lat": f_lat,
                            "lon": f_lon,
                            "device_id": new_dev,
                            "status": "FAILED",
                            "occurred_at": base_dt + timedelta(minutes=fail_i * 5),
                            "is_synthetic_fraud": False,
                            "fraud_scenario": None,
                        }
                    )
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(65000.0, prof["mean_spend"] * 6.5), 2),
                        "transaction_type": "PURCHASE",
                        "channel": "CREDIT_CARD",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Luxury Jewellery"]),
                        "merchant_category": "Luxury Jewellery",
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt + timedelta(minutes=18),
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "REPEATED_FAILED_ATTEMPTS",
                    }
                )
            elif scenario_type == 6:
                # Card testing: 3 small probes followed by large drain
                for probe_i in range(3):
                    raw_tx_specs.append(
                        {
                            "customer": cust,
                            "profile": prof,
                            "account": acc,
                            "amount": round(rng.uniform(10.0, 99.0), 2),
                            "transaction_type": "PURCHASE",
                            "channel": "CREDIT_CARD",
                            "merchant_name": "QuickTest Digital",
                            "merchant_category": "Utilities & Telecom",
                            "city": f_city,
                            "country": "India",
                            "lat": f_lat,
                            "lon": f_lon,
                            "device_id": new_dev,
                            "status": "SUCCESS",
                            "occurred_at": base_dt + timedelta(minutes=probe_i * 3),
                            "is_synthetic_fraud": False,
                            "fraud_scenario": None,
                        }
                    )
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(55000.0, prof["mean_spend"] * 5.8), 2),
                        "transaction_type": "PURCHASE",
                        "channel": "CREDIT_CARD",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Crypto & Digital Assets"]),
                        "merchant_category": "Crypto & Digital Assets",
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt + timedelta(minutes=14),
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "SMALL_PROBES_THEN_LARGE",
                    }
                )
            elif scenario_type == 7:
                # High-risk merchant category + high amount + unfamiliar location
                cat = rng.choice(list(HIGH_RISK_MERCHANTS.keys()))
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(48000.0, prof["mean_spend"] * 5.0), 2),
                        "transaction_type": "TRANSFER",
                        "channel": "NEFT",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS[cat]),
                        "merchant_category": cat,
                        "city": f_city,
                        "country": "India",
                        "lat": f_lat,
                        "lon": f_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt,
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "UNUSUAL_MERCHANT_CATEGORY",
                    }
                )
            elif scenario_type == 8:
                # Sudden spending shift (3 consecutive high-value txns in new device/city)
                for shift_i in range(3):
                    raw_tx_specs.append(
                        {
                            "customer": cust,
                            "profile": prof,
                            "account": acc,
                            "amount": round(max(42000.0, prof["mean_spend"] * 4.8), 2),
                            "transaction_type": "TRANSFER",
                            "channel": "IMPS",
                            "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Cross-Border Remittance"]),
                            "merchant_category": "Cross-Border Remittance",
                            "city": f_city,
                            "country": "India",
                            "lat": f_lat,
                            "lon": f_lon,
                            "device_id": new_dev,
                            "status": "SUCCESS",
                            "occurred_at": base_dt + timedelta(minutes=shift_i * 12),
                            "is_synthetic_fraud": True,
                            "fraud_scenario": "BEHAVIOURAL_SPEND_SHIFT",
                        }
                    )
            else:
                # Geographically implausible travel: home city tx followed 20 mins later by distant/foreign city
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(prof["mean_spend"] * 0.9, 2),
                        "transaction_type": "PURCHASE",
                        "channel": "UPI",
                        "merchant_name": rng.choice(NORMAL_MERCHANTS["Food & Dining"]),
                        "merchant_category": "Food & Dining",
                        "city": prof["city"],
                        "country": "India",
                        "lat": prof["lat"],
                        "lon": prof["lon"],
                        "device_id": prof["known_devs"][0],
                        "status": "SUCCESS",
                        "occurred_at": base_dt,
                        "is_synthetic_fraud": False,
                        "fraud_scenario": None,
                    }
                )
                fc_name, fc_country, fc_lat, fc_lon = rng.choice(FOREIGN_CITIES)
                raw_tx_specs.append(
                    {
                        "customer": cust,
                        "profile": prof,
                        "account": acc,
                        "amount": round(max(55000.0, prof["mean_spend"] * 5.2), 2),
                        "transaction_type": "PURCHASE",
                        "channel": "CREDIT_CARD",
                        "merchant_name": rng.choice(HIGH_RISK_MERCHANTS["Luxury Jewellery"]),
                        "merchant_category": "Luxury Jewellery",
                        "city": fc_name,
                        "country": fc_country,
                        "lat": fc_lat,
                        "lon": fc_lon,
                        "device_id": new_dev,
                        "status": "SUCCESS",
                        "occurred_at": base_dt + timedelta(minutes=22),
                        "is_synthetic_fraud": True,
                        "fraud_scenario": "IMPLAUSIBLE_TRAVEL",
                    }
                )

        # Sort ALL transactions strictly chronologically so evaluation has zero future-data leakage
        raw_tx_specs.sort(key=lambda x: x["occurred_at"])

        history_by_customer: Dict[int, List[HistoricalTxSnapshot]] = defaultdict(list)
        tx_objects: List[Transaction] = []
        eval_results = []
        ml_feature_list: List[Dict[str, float]] = []
        ground_truth_list: List[bool] = []
        rule_flagged_list: List[bool] = []

        for seq, spec in enumerate(raw_tx_specs, start=1):
            cust: Customer = spec["customer"]
            prof = spec["profile"]
            prior = history_by_customer[cust.id]

            candidate = CandidateTxContext(
                amount=spec["amount"],
                city=spec["city"],
                country=spec["country"],
                latitude=spec["lat"],
                longitude=spec["lon"],
                device_id=spec["device_id"],
                merchant_category=spec["merchant_category"],
                status=spec["status"],
                occurred_at=spec["occurred_at"],
                home_city=prof["city"],
                known_devices=prof["known_devs"],
            )
            res = evaluate_transaction_rules(
                candidate,
                prior,
                rules_map,
                alert_threshold=alert_threshold,
                rule_version="v1.0.0",
            )
            eval_results.append(res)
            ml_feature_list.append(res.ml_features)
            ground_truth_list.append(bool(spec["is_synthetic_fraud"]))
            rule_flagged_list.append(bool(res.is_flagged))

            tx = Transaction(
                transaction_ref=f"TXN-2026-{seq:06d}",
                customer_id=cust.id,
                account_id=spec["account"].id,
                amount=Decimal(f"{spec['amount']:.2f}"),
                currency="INR",
                transaction_type=spec["transaction_type"],
                channel=spec["channel"],
                merchant_name=spec["merchant_name"],
                merchant_category=spec["merchant_category"],
                city=spec["city"],
                country=spec["country"],
                latitude=Decimal(f"{spec['lat']:.6f}"),
                longitude=Decimal(f"{spec['lon']:.6f}"),
                device_id=spec["device_id"],
                status=spec["status"],
                occurred_at=spec["occurred_at"],
                is_simulated=False,
                is_synthetic_fraud=spec["is_synthetic_fraud"],
                fraud_scenario=spec["fraud_scenario"],
            )
            tx_objects.append(tx)

            # Append to causal history AFTER evaluation
            prior.append(
                HistoricalTxSnapshot(
                    amount=spec["amount"],
                    city=spec["city"],
                    country=spec["country"],
                    latitude=spec["lat"],
                    longitude=spec["lon"],
                    device_id=spec["device_id"],
                    merchant_category=spec["merchant_category"],
                    status=spec["status"],
                    occurred_at=spec["occurred_at"],
                )
            )

        # Train & evaluate Isolation Forest on chronological 70/30 split
        fraud_rate = sum(1 for g in ground_truth_list if g) / max(len(ground_truth_list), 1)
        contamination = max(0.02, min(0.06, round(fraud_rate, 3)))
        metrics_payload = train_and_evaluate_isolation_forest(
            ml_feature_list,
            ground_truth_list,
            rule_flagged_list,
            contamination=contamination,
            random_state=42,
        )
        ml_scores = score_batch_ml(ml_feature_list)

        db.add_all(tx_objects)
        db.flush()

        assessments: List[RiskAssessment] = []
        for tx, res, (ml_score, ml_anom) in zip(tx_objects, eval_results, ml_scores):
            ra = RiskAssessment(
                transaction_id=tx.id,
                risk_score=res.risk_score,
                risk_level=res.risk_level,
                rule_version=res.rule_version,
                is_flagged=res.is_flagged,
                ml_anomaly_score=ml_score,
                ml_is_anomaly=ml_anom,
                recommended_action=res.recommended_action,
                explanation_summary=res.explanation_summary,
                evaluated_at=tx.occurred_at,
            )
            assessments.append(ra)

        db.add_all(assessments)
        db.flush()

        factor_rows: List[RiskFactor] = []
        alerts_to_add: List[FraudAlert] = []
        flagged_cust_counts: Dict[int, int] = defaultdict(int)
        crit_cust_counts: Dict[int, int] = defaultdict(int)

        alert_seq = 0
        for tx, ra, res in zip(tx_objects, assessments, eval_results):
            for f in res.factors:
                factor_rows.append(
                    RiskFactor(
                        assessment_id=ra.id,
                        rule_code=f.rule_code,
                        factor_name=f.factor_name,
                        points=f.points,
                        evidence=f.evidence,
                    )
                )

            if res.is_flagged:
                flagged_cust_counts[tx.customer_id] += 1
                if res.risk_level == "CRITICAL":
                    crit_cust_counts[tx.customer_id] += 1

                alert_seq += 1
                # Assign realistic investigation states for historical alerts; keep recent ~30% OPEN
                age_days = (ANCHOR_UTC - tx.occurred_at).total_seconds() / 86400.0
                if age_days <= 18:
                    status_val = AlertStatus.OPEN.value
                    assigned_id = None
                    res_reason = None
                    resolved_at = None
                elif age_days <= 35:
                    status_val = AlertStatus.UNDER_REVIEW.value
                    assigned_id = demo_analyst.id
                    res_reason = None
                    resolved_at = None
                else:
                    if tx.is_synthetic_fraud:
                        status_val = AlertStatus.CONFIRMED_FRAUD.value
                        res_reason = "Verified multi-indicator anomalous activity matching unauthorized account takeover pattern."
                    else:
                        status_val = rng.choice([AlertStatus.FALSE_POSITIVE.value, AlertStatus.RESOLVED.value])
                        res_reason = (
                            "Customer verified legitimate travel/high-value purchase via callback simulation."
                            if status_val == AlertStatus.FALSE_POSITIVE.value
                            else "Reviewed and cleared after behavioural baseline check."
                        )
                    assigned_id = demo_analyst.id
                    resolved_at = tx.occurred_at + timedelta(hours=rng.randint(2, 36))

                alerts_to_add.append(
                    FraudAlert(
                        alert_ref=f"ALT-2026-{alert_seq:06d}",
                        transaction_id=tx.id,
                        customer_id=tx.customer_id,
                        risk_score=res.risk_score,
                        risk_level=res.risk_level,
                        status=status_val,
                        assigned_to_user_id=assigned_id,
                        resolution_reason=res_reason,
                        created_at=tx.occurred_at,
                        updated_at=resolved_at or tx.occurred_at,
                        resolved_at=resolved_at,
                    )
                )

        db.add_all(factor_rows)
        db.add_all(alerts_to_add)
        db.flush()

        # Add sample investigation notes on resolved/under-review alerts
        notes_to_add: List[InvestigationNote] = []
        for alert in alerts_to_add[:60]:
            if alert.status != AlertStatus.OPEN.value:
                notes_to_add.append(
                    InvestigationNote(
                        alert_id=alert.id,
                        author_user_id=demo_analyst.id,
                        note_text=(
                            f"Reviewed risk factors for {alert.alert_ref}. "
                            + (alert.resolution_reason or "Escalated for verification.")
                        ),
                        created_at=alert.updated_at,
                    )
                )
        db.add_all(notes_to_add)

        # Update customer risk tiers
        for cust in customers:
            if crit_cust_counts[cust.id] >= 2:
                cust.risk_tier = "CRITICAL"
            elif flagged_cust_counts[cust.id] >= 2 or crit_cust_counts[cust.id] == 1:
                cust.risk_tier = "HIGH"
            elif flagged_cust_counts[cust.id] == 1:
                cust.risk_tier = "MEDIUM"
            else:
                cust.risk_tier = "LOW"

        db.add(
            AuditLog(
                user_id=admin_user.id,
                user_email=admin_user.email,
                user_role=admin_user.role,
                action="SYSTEM_SEED_COMPLETED",
                resource_type="database",
                resource_id="v1.0.0",
                updated_value=json.dumps(
                    {
                        "customers": len(customers),
                        "transactions": len(tx_objects),
                        "alerts": len(alerts_to_add),
                        "synthetic_fraud_cases": sum(1 for g in ground_truth_list if g),
                    }
                ),
                ip_address="127.0.0.1",
                details="Deterministic synthetic dataset seeded and Isolation Forest trained.",
            )
        )

        db.commit()
        print(
            f"Seed completed: {len(customers)} customers, {len(accounts)} accounts, "
            f"{len(tx_objects)} transactions, {len(alerts_to_add)} alerts, "
            f"{sum(1 for g in ground_truth_list if g)} synthetic fraud cases "
            f"({metrics_payload['fraud_rate_percent']}%)."
        )
        print("Rule Engine Test Metrics:", json.dumps(metrics_payload["rule_engine_metrics"]))
        print("Isolation Forest Test Metrics:", json.dumps(metrics_payload["isolation_forest_metrics"]))
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed FinGuard synthetic banking dataset.")
    parser.add_argument("--force-reset", action="store_true", help="Reset synthetic data before seeding.")
    args = parser.parse_args()
    run_seed(force_reset=args.force_reset)
