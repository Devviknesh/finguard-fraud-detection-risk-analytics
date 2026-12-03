from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.alert import AlertStatus, FraudAlert
from app.models.risk import RiskAssessment, RiskConfigVersion, RiskFactor
from app.models.transaction import Transaction
from app.schemas.analytics import DashboardSummaryResponse
from app.services.ml_engine import load_saved_model_metrics
from app.services.risk_engine import ensure_utc

IST = ZoneInfo("Asia/Kolkata")


def get_dashboard_summary(
    db: Session,
    *,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    risk_level: Optional[str] = None,
    demo_sid: Optional[str] = None,
) -> DashboardSummaryResponse:
    tx_query = db.query(Transaction).outerjoin(RiskAssessment, RiskAssessment.transaction_id == Transaction.id)
    if demo_sid:
        tx_query = tx_query.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    if start_date:
        tx_query = tx_query.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date:
        tx_query = tx_query.filter(Transaction.occurred_at <= ensure_utc(end_date))
    if risk_level:
        tx_query = tx_query.filter(RiskAssessment.risk_level == risk_level.upper())

    total_tx = tx_query.count()
    total_val = tx_query.with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar() or 0

    flagged_q = tx_query.filter(RiskAssessment.is_flagged.is_(True))
    flagged_tx = flagged_q.count()
    flagged_val = flagged_q.with_entities(func.coalesce(func.sum(Transaction.amount), 0)).scalar() or 0

    high_risk = tx_query.filter(RiskAssessment.risk_level == "HIGH").count()
    critical_risk = tx_query.filter(RiskAssessment.risk_level == "CRITICAL").count()

    alert_q = db.query(FraudAlert).join(Transaction, Transaction.id == FraudAlert.transaction_id)
    if demo_sid:
        alert_q = alert_q.filter(or_(FraudAlert.demo_session_id.is_(None), FraudAlert.demo_session_id == demo_sid))
    if start_date:
        alert_q = alert_q.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date:
        alert_q = alert_q.filter(Transaction.occurred_at <= ensure_utc(end_date))
    if risk_level:
        alert_q = alert_q.filter(FraudAlert.risk_level == risk_level.upper())

    open_alerts = alert_q.filter(FraudAlert.status == AlertStatus.OPEN.value).count()
    under_review = alert_q.filter(FraudAlert.status == AlertStatus.UNDER_REVIEW.value).count()
    confirmed_fraud = alert_q.filter(FraudAlert.status == AlertStatus.CONFIRMED_FRAUD.value).count()
    false_positives = alert_q.filter(FraudAlert.status == AlertStatus.FALSE_POSITIVE.value).count()

    cfg = db.query(RiskConfigVersion).filter(RiskConfigVersion.is_active.is_(True)).order_by(RiskConfigVersion.id.desc()).first()
    threshold = cfg.alert_threshold if cfg else 60

    return DashboardSummaryResponse(
        total_transactions=int(total_tx),
        total_transaction_value=Decimal(str(round(float(total_val), 2))),
        flagged_transactions=int(flagged_tx),
        high_risk_transactions=int(high_risk),
        critical_risk_transactions=int(critical_risk),
        open_fraud_alerts=int(open_alerts),
        under_review_alerts=int(under_review),
        confirmed_synthetic_fraud_cases=int(confirmed_fraud),
        false_positive_cases=int(false_positives),
        flagged_transaction_value=Decimal(str(round(float(flagged_val), 2))),
        alert_threshold=threshold,
    )


def get_risk_distribution(
    db: Session,
    *,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    demo_sid: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query = (
        db.query(
            RiskAssessment.risk_level,
            func.count(RiskAssessment.id),
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Transaction, Transaction.id == RiskAssessment.transaction_id)
    )
    if demo_sid:
        query = query.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    if start_date:
        query = query.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date:
        query = query.filter(Transaction.occurred_at <= ensure_utc(end_date))

    rows = query.group_by(RiskAssessment.risk_level).all()
    by_level = {r[0]: (int(r[1]), float(r[2])) for r in rows}

    order = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    return [
        {
            "risk_level": lvl,
            "count": by_level.get(lvl, (0, 0.0))[0],
            "total_value": round(by_level.get(lvl, (0, 0.0))[1], 2),
        }
        for lvl in order
    ]


def get_transaction_analytics(
    db: Session,
    *,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    demo_sid: Optional[str] = None,
) -> Dict[str, Any]:
    base_q = (
        db.query(
            Transaction.channel,
            Transaction.merchant_category,
            Transaction.city,
            Transaction.amount,
            RiskAssessment.risk_score,
            RiskAssessment.is_flagged,
        )
        .join(RiskAssessment, RiskAssessment.transaction_id == Transaction.id)
    )
    if demo_sid:
        base_q = base_q.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    if start_date:
        base_q = base_q.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date:
        base_q = base_q.filter(Transaction.occurred_at <= ensure_utc(end_date))

    rows = base_q.all()

    channels: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"name": "", "count": 0, "flagged_count": 0, "total_value": 0.0, "score_sum": 0}
    )
    categories: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"name": "", "count": 0, "flagged_count": 0, "total_value": 0.0, "score_sum": 0}
    )
    cities: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"name": "", "count": 0, "flagged_count": 0, "total_value": 0.0, "score_sum": 0}
    )

    for ch, cat, city, amt, score, flagged in rows:
        val = float(amt)
        for bucket, key in ((channels, ch), (categories, cat), (cities, city)):
            b = bucket[key]
            b["name"] = key
            b["count"] += 1
            b["flagged_count"] += 1 if flagged else 0
            b["total_value"] += val
            b["score_sum"] += int(score or 0)

    def finalize(bucket: Dict[str, Dict[str, Any]], sort_key: str = "count", limit: int | None = None):
        items = []
        for item in bucket.values():
            cnt = item["count"]
            items.append(
                {
                    "name": item["name"],
                    "count": cnt,
                    "flagged_count": item["flagged_count"],
                    "total_value": round(item["total_value"], 2),
                    "avg_risk_score": round(item["score_sum"] / cnt, 1) if cnt else 0.0,
                }
            )
        items.sort(key=lambda x: x[sort_key], reverse=True)
        return items[:limit] if limit else items

    # Top triggered risk indicators
    factor_rows = (
        db.query(RiskFactor.rule_code, RiskFactor.factor_name, func.count(RiskFactor.id))
        .group_by(RiskFactor.rule_code, RiskFactor.factor_name)
        .order_by(func.count(RiskFactor.id).desc())
        .all()
    )
    top_indicators = [
        {"rule_code": r[0], "factor_name": r[1], "count": int(r[2])}
        for r in factor_rows
    ]

    # Alert resolution breakdown
    alert_rows = (
        db.query(FraudAlert.status, func.count(FraudAlert.id))
        .group_by(FraudAlert.status)
        .all()
    )
    alert_breakdown = [{"status": r[0], "count": int(r[1])} for r in alert_rows]

    return {
        "by_channel": finalize(channels, sort_key="count"),
        "by_category": finalize(categories, sort_key="total_value", limit=10),
        "by_location": finalize(cities, sort_key="flagged_count", limit=10),
        "top_indicators": top_indicators,
        "alert_resolution_breakdown": alert_breakdown,
    }


def get_fraud_trends(
    db: Session,
    *,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    demo_sid: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query = (
        db.query(
            Transaction.occurred_at,
            Transaction.amount,
            RiskAssessment.is_flagged,
            FraudAlert.status,
        )
        .join(RiskAssessment, RiskAssessment.transaction_id == Transaction.id)
        .outerjoin(FraudAlert, FraudAlert.transaction_id == Transaction.id)
    )
    if demo_sid:
        query = query.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    if start_date:
        query = query.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date:
        query = query.filter(Transaction.occurred_at <= ensure_utc(end_date))

    daily: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "date": "",
            "total_transactions": 0,
            "flagged_transactions": 0,
            "total_value": 0.0,
            "flagged_value": 0.0,
            "alerts_created": 0,
            "confirmed_fraud": 0,
        }
    )

    for occurred_at, amount, is_flagged, alert_status in query.all():
        dt_ist = ensure_utc(occurred_at).astimezone(IST)
        day_str = dt_ist.strftime("%Y-%m-%d")
        bucket = daily[day_str]
        bucket["date"] = day_str
        val = float(amount)
        bucket["total_transactions"] += 1
        bucket["total_value"] += val
        if is_flagged:
            bucket["flagged_transactions"] += 1
            bucket["flagged_value"] += val
        if alert_status is not None:
            bucket["alerts_created"] += 1
            if alert_status == AlertStatus.CONFIRMED_FRAUD.value:
                bucket["confirmed_fraud"] += 1

    result = sorted(daily.values(), key=lambda x: x["date"])
    for item in result:
        item["total_value"] = round(item["total_value"], 2)
        item["flagged_value"] = round(item["flagged_value"], 2)
    return result


def get_model_performance() -> Dict[str, Any]:
    return load_saved_model_metrics()
