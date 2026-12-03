from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.risk import RiskConfigVersion, RiskRule
from app.models.transaction import Transaction

IST = ZoneInfo("Asia/Kolkata")

HIGH_RISK_CATEGORIES = {
    "Crypto & Digital Assets",
    "Luxury Jewellery",
    "Gambling & Betting",
    "Cross-Border Remittance",
    "Offshore Wire",
}

DEFAULT_RULES_SEED: List[Dict[str, Any]] = [
    {
        "rule_code": "HIGH_AMOUNT_DEVIATION",
        "name": "Amount significantly above customer average",
        "description": "Triggers when transaction amount is substantially higher than the customer's prior historical average (or exceeds new-customer fallback threshold).",
        "weight": 25,
        "threshold_config": {"multiplier": 3.0, "min_amount": 10000.0, "new_customer_threshold": 50000.0},
    },
    {
        "rule_code": "HIGH_FREQUENCY_VELOCITY",
        "name": "High transaction frequency",
        "description": "Triggers when multiple transactions occur within a short rolling time window (1 hour or 24 hours).",
        "weight": 20,
        "threshold_config": {"tx_1h_threshold": 3, "tx_24h_threshold": 6},
    },
    {
        "rule_code": "UNFAMILIAR_LOCATION",
        "name": "Unfamiliar transaction location",
        "description": "Triggers when the transaction originates from a city not observed in the customer's prior history or registered home city.",
        "weight": 15,
        "threshold_config": {"require_history": True},
    },
    {
        "rule_code": "NEW_OR_UNFAMILIAR_DEVICE",
        "name": "New or unfamiliar device",
        "description": "Triggers when a transaction uses a device identifier not previously associated with the customer.",
        "weight": 10,
        "threshold_config": {"require_known_baseline": True},
    },
    {
        "rule_code": "UNUSUAL_TIME",
        "name": "Unusual transaction time",
        "description": "Triggers for late-night IST activity (00:00–05:00 IST) inconsistent with the customer's historical time-of-day profile.",
        "weight": 10,
        "threshold_config": {"start_hour_ist": 0, "end_hour_ist": 5, "max_hist_night_ratio": 0.15},
    },
    {
        "rule_code": "REPEATED_FAILED_ATTEMPTS",
        "name": "Multiple recent failed transactions",
        "description": "Triggers when multiple failed transaction attempts precede the current transaction within 2 hours.",
        "weight": 10,
        "threshold_config": {"failed_2h_threshold": 2, "window_hours": 2},
    },
    {
        "rule_code": "UNUSUAL_MERCHANT_CATEGORY",
        "name": "Unusual merchant category",
        "description": "Triggers for high-risk merchant categories or anomalous unseen categories with elevated spend.",
        "weight": 10,
        "threshold_config": {"unseen_min_amount": 15000.0},
    },
    {
        "rule_code": "IMPLAUSIBLE_TRAVEL",
        "name": "Geographically implausible travel",
        "description": "Triggers when distance and elapsed time from the immediately preceding transaction imply physically implausible travel speed (>800 km/h).",
        "weight": 25,
        "threshold_config": {"min_distance_km": 500.0, "max_speed_kmh": 800.0, "max_hours": 4.0},
    },
]


@dataclass
class HistoricalTxSnapshot:
    amount: float
    city: str
    country: str
    latitude: float
    longitude: float
    device_id: str
    merchant_category: str
    status: str
    occurred_at: datetime


@dataclass
class CandidateTxContext:
    amount: float
    city: str
    country: str
    latitude: float
    longitude: float
    device_id: str
    merchant_category: str
    status: str
    occurred_at: datetime
    home_city: str
    known_devices: List[str] = field(default_factory=list)


@dataclass
class TriggeredFactor:
    rule_code: str
    factor_name: str
    points: int
    evidence: str


@dataclass
class RuleEvaluationResult:
    risk_score: int
    risk_level: str
    rule_version: str
    is_flagged: bool
    recommended_action: str
    explanation_summary: str
    factors: List[TriggeredFactor]
    ml_features: Dict[str, float]


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def classify_risk_level(score: int) -> Tuple[str, str]:
    if score >= 80:
        return "CRITICAL", "Refer immediately for manual fraud investigation."
    if score >= 60:
        return "HIGH", "Refer for Risk Analyst investigation and verification."
    if score >= 30:
        return "MEDIUM", "Elevated risk score; monitor subsequent customer activity."
    return "LOW", "Standard processing; no escalation required."


def extract_causal_ml_features(
    tx: CandidateTxContext, prior_history: Sequence[HistoricalTxSnapshot]
) -> Dict[str, float]:
    """Compute strictly causal ML features using ONLY transactions before tx.occurred_at."""
    tx_dt = ensure_utc(tx.occurred_at)
    tx_ist = tx_dt.astimezone(IST)

    prior_sorted = sorted(prior_history, key=lambda h: ensure_utc(h.occurred_at))
    prior_count = len(prior_sorted)

    if prior_count > 0:
        avg_amount = sum(h.amount for h in prior_sorted) / prior_count
        ratio = tx.amount / max(avg_amount, 1.0)
    else:
        ratio = 1.0

    cutoff_1h = tx_dt - timedelta(hours=1)
    cutoff_2h = tx_dt - timedelta(hours=2)
    cutoff_24h = tx_dt - timedelta(hours=24)

    tx_count_1h = sum(1 for h in prior_sorted if ensure_utc(h.occurred_at) >= cutoff_1h)
    tx_count_24h = sum(1 for h in prior_sorted if ensure_utc(h.occurred_at) >= cutoff_24h)
    failed_count_2h = sum(
        1 for h in prior_sorted if ensure_utc(h.occurred_at) >= cutoff_2h and h.status == "FAILED"
    )

    seen_devices = set(tx.known_devices) | {h.device_id for h in prior_sorted}
    seen_cities = {tx.home_city.lower()} | {h.city.lower() for h in prior_sorted}
    seen_cats = {h.merchant_category for h in prior_sorted}

    is_new_device = 1.0 if (seen_devices and tx.device_id not in seen_devices) else 0.0
    is_unfamiliar_location = 1.0 if tx.city.lower() not in seen_cities else 0.0
    is_unfamiliar_cat = 1.0 if (tx.merchant_category in HIGH_RISK_CATEGORIES or (prior_count >= 3 and tx.merchant_category not in seen_cats)) else 0.0

    minutes_since_prev = 1440.0
    travel_speed_kmh = 0.0
    if prior_sorted:
        prev = prior_sorted[-1]
        prev_dt = ensure_utc(prev.occurred_at)
        elapsed_min = max((tx_dt - prev_dt).total_seconds() / 60.0, 0.1)
        minutes_since_prev = min(elapsed_min, 10080.0)
        dist = haversine_km(prev.latitude, prev.longitude, tx.latitude, tx.longitude)
        elapsed_hours = max(elapsed_min / 60.0, 1.0 / 60.0)
        travel_speed_kmh = min(dist / elapsed_hours, 5000.0)

    return {
        "amount_log": math.log1p(max(tx.amount, 0.0)),
        "amount_to_hist_avg_ratio": min(ratio, 50.0),
        "tx_count_1h": float(tx_count_1h),
        "tx_count_24h": float(tx_count_24h),
        "minutes_since_prev_tx": float(minutes_since_prev),
        "hour_ist": float(tx_ist.hour),
        "is_new_device": is_new_device,
        "is_unfamiliar_location": is_unfamiliar_location,
        "is_unfamiliar_merchant_cat": is_unfamiliar_cat,
        "failed_count_2h": float(failed_count_2h),
        "travel_speed_kmh": float(travel_speed_kmh),
    }


def evaluate_transaction_rules(
    tx: CandidateTxContext,
    prior_history: Sequence[HistoricalTxSnapshot],
    rules_by_code: Dict[str, Dict[str, Any]],
    alert_threshold: int = 60,
    rule_version: str = "v1.0.0",
) -> RuleEvaluationResult:
    """Evaluate a transaction against configurable rules using strictly causal prior history."""
    tx_dt = ensure_utc(tx.occurred_at)
    tx_ist = tx_dt.astimezone(IST)
    prior_sorted = sorted(
        [h for h in prior_history if ensure_utc(h.occurred_at) < tx_dt],
        key=lambda h: ensure_utc(h.occurred_at),
    )
    prior_count = len(prior_sorted)
    ml_features = extract_causal_ml_features(tx, prior_sorted)

    factors: List[TriggeredFactor] = []

    def get_rule(code: str) -> Optional[Dict[str, Any]]:
        cfg = rules_by_code.get(code)
        if not cfg or not cfg.get("is_enabled", True):
            return None
        return cfg

    # 1. HIGH_AMOUNT_DEVIATION
    r_amt = get_rule("HIGH_AMOUNT_DEVIATION")
    if r_amt:
        t = r_amt.get("threshold_config", {})
        mult = float(t.get("multiplier", 3.0))
        min_amt = float(t.get("min_amount", 10000.0))
        new_cust_amt = float(t.get("new_customer_threshold", 50000.0))
        if prior_count >= 3:
            avg_amt = sum(h.amount for h in prior_sorted) / prior_count
            if avg_amt > 0 and tx.amount >= max(avg_amt * mult, min_amt):
                factors.append(
                    TriggeredFactor(
                        rule_code="HIGH_AMOUNT_DEVIATION",
                        factor_name="Transaction amount is substantially higher than historical average",
                        points=int(r_amt["weight"]),
                        evidence=f"Amount INR {tx.amount:,.2f} is {tx.amount / avg_amt:.1f}x the prior average (INR {avg_amt:,.2f}).",
                    )
                )
        elif tx.amount >= new_cust_amt:
            factors.append(
                TriggeredFactor(
                    rule_code="HIGH_AMOUNT_DEVIATION",
                    factor_name="High transaction amount for limited customer history",
                    points=int(r_amt["weight"]),
                    evidence=f"Customer has {prior_count} prior transactions; amount INR {tx.amount:,.2f} exceeds fallback threshold INR {new_cust_amt:,.2f}.",
                )
            )

    # 2. HIGH_FREQUENCY_VELOCITY
    r_freq = get_rule("HIGH_FREQUENCY_VELOCITY")
    if r_freq:
        t = r_freq.get("threshold_config", {})
        c1h = int(t.get("tx_1h_threshold", 3))
        c24h = int(t.get("tx_24h_threshold", 6))
        cnt_1h = int(ml_features["tx_count_1h"])
        cnt_24h = int(ml_features["tx_count_24h"])
        if cnt_1h >= c1h or cnt_24h >= c24h:
            factors.append(
                TriggeredFactor(
                    rule_code="HIGH_FREQUENCY_VELOCITY",
                    factor_name="Multiple transactions within a short time window",
                    points=int(r_freq["weight"]),
                    evidence=f"{cnt_1h} transactions in prior 60 mins and {cnt_24h} in prior 24 hours.",
                )
            )

    # 3. UNFAMILIAR_LOCATION
    r_loc = get_rule("UNFAMILIAR_LOCATION")
    if r_loc:
        seen_cities = {tx.home_city.lower()} | {h.city.lower() for h in prior_sorted}
        if tx.city.lower() not in seen_cities:
            factors.append(
                TriggeredFactor(
                    rule_code="UNFAMILIAR_LOCATION",
                    factor_name="Previously unseen transaction location",
                    points=int(r_loc["weight"]),
                    evidence=f"Location '{tx.city}, {tx.country}' does not match home city ({tx.home_city}) or prior history.",
                )
            )

    # 4. NEW_OR_UNFAMILIAR_DEVICE
    r_dev = get_rule("NEW_OR_UNFAMILIAR_DEVICE")
    if r_dev:
        known = set(tx.known_devices) | {h.device_id for h in prior_sorted}
        if known and tx.device_id not in known:
            factors.append(
                TriggeredFactor(
                    rule_code="NEW_OR_UNFAMILIAR_DEVICE",
                    factor_name="New or unfamiliar device detected",
                    points=int(r_dev["weight"]),
                    evidence=f"Device '{tx.device_id}' is not among customer's {len(known)} previously observed device(s).",
                )
            )

    # 5. UNUSUAL_TIME
    r_time = get_rule("UNUSUAL_TIME")
    if r_time:
        t = r_time.get("threshold_config", {})
        start_h = int(t.get("start_hour_ist", 0))
        end_h = int(t.get("end_hour_ist", 5))
        max_ratio = float(t.get("max_hist_night_ratio", 0.15))
        if start_h <= tx_ist.hour < end_h:
            baseline_prior = [h for h in prior_sorted if ensure_utc(h.occurred_at) < tx_dt - timedelta(hours=2)]
            if len(baseline_prior) >= 4:
                night_txns = sum(
                    1
                    for h in baseline_prior
                    if start_h <= ensure_utc(h.occurred_at).astimezone(IST).hour < end_h
                )
                night_ratio = night_txns / len(baseline_prior)
            else:
                night_ratio = 0.0
            if night_ratio <= max_ratio:
                factors.append(
                    TriggeredFactor(
                        rule_code="UNUSUAL_TIME",
                        factor_name="Unusual transaction time (late-night IST window)",
                        points=int(r_time["weight"]),
                        evidence=f"Occurred at {tx_ist.strftime('%H:%M')} IST; customer historical night-activity ratio is {night_ratio:.0%}.",
                    )
                )

    # 6. REPEATED_FAILED_ATTEMPTS
    r_fail = get_rule("REPEATED_FAILED_ATTEMPTS")
    if r_fail:
        t = r_fail.get("threshold_config", {})
        fail_thresh = int(t.get("failed_2h_threshold", 2))
        failed_cnt = int(ml_features["failed_count_2h"])
        if failed_cnt >= fail_thresh:
            factors.append(
                TriggeredFactor(
                    rule_code="REPEATED_FAILED_ATTEMPTS",
                    factor_name="Multiple recent failed transaction attempts",
                    points=int(r_fail["weight"]),
                    evidence=f"{failed_cnt} failed transactions recorded for this customer in the preceding 2 hours.",
                )
            )

    # 7. UNUSUAL_MERCHANT_CATEGORY
    r_cat = get_rule("UNUSUAL_MERCHANT_CATEGORY")
    if r_cat:
        t = r_cat.get("threshold_config", {})
        unseen_min_amt = float(t.get("unseen_min_amount", 15000.0))
        seen_cats = {h.merchant_category for h in prior_sorted}
        if tx.merchant_category in HIGH_RISK_CATEGORIES:
            factors.append(
                TriggeredFactor(
                    rule_code="UNUSUAL_MERCHANT_CATEGORY",
                    factor_name="High-risk or unusual merchant category",
                    points=int(r_cat["weight"]),
                    evidence=f"Merchant category '{tx.merchant_category}' is classified as elevated-risk.",
                )
            )
        elif prior_count >= 5 and tx.merchant_category not in seen_cats and tx.amount >= unseen_min_amt:
            factors.append(
                TriggeredFactor(
                    rule_code="UNUSUAL_MERCHANT_CATEGORY",
                    factor_name="Unfamiliar merchant category with high spend",
                    points=int(r_cat["weight"]),
                    evidence=f"First transaction in category '{tx.merchant_category}' with amount INR {tx.amount:,.2f}.",
                )
            )

    # 8. IMPLAUSIBLE_TRAVEL
    r_travel = get_rule("IMPLAUSIBLE_TRAVEL")
    if r_travel and prior_sorted:
        t = r_travel.get("threshold_config", {})
        min_dist = float(t.get("min_distance_km", 500.0))
        max_speed = float(t.get("max_speed_kmh", 800.0))
        max_hours = float(t.get("max_hours", 4.0))
        prev = prior_sorted[-1]
        prev_dt = ensure_utc(prev.occurred_at)
        elapsed_hours = (tx_dt - prev_dt).total_seconds() / 3600.0
        if 0 < elapsed_hours <= max_hours:
            dist = haversine_km(prev.latitude, prev.longitude, tx.latitude, tx.longitude)
            speed = dist / max(elapsed_hours, 1.0 / 60.0)
            if dist >= min_dist and speed >= max_speed:
                factors.append(
                    TriggeredFactor(
                        rule_code="IMPLAUSIBLE_TRAVEL",
                        factor_name="Geographically implausible travel velocity",
                        points=int(r_travel["weight"]),
                        evidence=(
                            f"{dist:,.0f} km from prior transaction in {prev.city} within "
                            f"{elapsed_hours * 60:.0f} mins ({speed:,.0f} km/h implied speed)."
                        ),
                    )
                )

    raw_score = sum(f.points for f in factors)
    risk_score = min(100, raw_score)
    risk_level, recommended_action = classify_risk_level(risk_score)
    is_flagged = risk_score >= alert_threshold

    if factors:
        summary_parts = [f"{f.factor_name} (+{f.points})" for f in factors]
        explanation_summary = (
            f"Heuristic risk score {risk_score}/100 ({risk_level}). Triggered indicators: "
            + "; ".join(summary_parts)
            + "."
        )
    else:
        explanation_summary = f"Heuristic risk score {risk_score}/100 ({risk_level}). No risk indicators triggered."

    return RuleEvaluationResult(
        risk_score=risk_score,
        risk_level=risk_level,
        rule_version=rule_version,
        is_flagged=is_flagged,
        recommended_action=recommended_action,
        explanation_summary=explanation_summary,
        factors=factors,
        ml_features=ml_features,
    )


def load_active_rules_map(db: Session) -> Tuple[Dict[str, Dict[str, Any]], int, str]:
    rules = db.query(RiskRule).all()
    if not rules:
        rules_map = {
            r["rule_code"]: {
                "weight": r["weight"],
                "is_enabled": True,
                "threshold_config": r["threshold_config"],
            }
            for r in DEFAULT_RULES_SEED
        }
    else:
        rules_map = {
            r.rule_code: {
                "weight": r.weight,
                "is_enabled": r.is_enabled,
                "threshold_config": json.loads(r.threshold_config_json or "{}"),
            }
            for r in rules
        }

    cfg = db.query(RiskConfigVersion).filter(RiskConfigVersion.is_active.is_(True)).order_by(RiskConfigVersion.id.desc()).first()
    alert_threshold = cfg.alert_threshold if cfg else 60
    version_tag = cfg.version_tag if cfg else "v1.0.0"
    return rules_map, alert_threshold, version_tag


def load_customer_prior_history(
    db: Session, customer_id: int, before_dt: datetime, demo_sid: Optional[str] = None
) -> List[HistoricalTxSnapshot]:
    from sqlalchemy import or_

    q = db.query(Transaction).filter(Transaction.customer_id == customer_id, Transaction.occurred_at < before_dt)
    if demo_sid:
        q = q.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    rows = q.order_by(Transaction.occurred_at.asc()).all()
    return [
        HistoricalTxSnapshot(
            amount=float(r.amount),
            city=r.city,
            country=r.country,
            latitude=float(r.latitude),
            longitude=float(r.longitude),
            device_id=r.device_id,
            merchant_category=r.merchant_category,
            status=r.status,
            occurred_at=r.occurred_at,
        )
        for r in rows
    ]


def build_candidate_context(
    customer: Customer,
    *,
    amount: Decimal,
    city: str,
    country: str,
    latitude: float,
    longitude: float,
    device_id: str,
    merchant_category: str,
    status: str,
    occurred_at: datetime,
) -> CandidateTxContext:
    known_devices = json.loads(customer.known_devices_json or "[]")
    return CandidateTxContext(
        amount=float(amount),
        city=city,
        country=country,
        latitude=latitude,
        longitude=longitude,
        device_id=device_id,
        merchant_category=merchant_category,
        status=status,
        occurred_at=ensure_utc(occurred_at),
        home_city=customer.city,
        known_devices=known_devices,
    )
