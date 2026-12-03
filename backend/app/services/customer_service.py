from collections import Counter
from decimal import Decimal
import json
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.models.alert import AlertStatus, FraudAlert
from app.models.customer import Customer
from app.models.transaction import Transaction
from app.schemas.customer import AccountOut, CustomerListResponse, CustomerOut, CustomerRiskProfile


def list_customers(
    db: Session,
    *,
    search: Optional[str] = None,
    risk_tier: Optional[str] = None,
    city: Optional[str] = None,
    segment: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> CustomerListResponse:
    query = db.query(Customer)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Customer.customer_code.ilike(term),
                Customer.full_name.ilike(term),
                Customer.email.ilike(term),
                Customer.city.ilike(term),
            )
        )
    if risk_tier:
        query = query.filter(Customer.risk_tier == risk_tier.upper())
    if city:
        query = query.filter(Customer.city.ilike(f"%{city.strip()}%"))
    if segment:
        query = query.filter(Customer.segment == segment)

    total = query.count()
    rows = query.order_by(Customer.id.asc()).offset((page - 1) * page_size).limit(page_size).all()
    return CustomerListResponse(
        items=[CustomerOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_customer_detail(db: Session, customer_id: int) -> CustomerOut:
    cust = db.query(Customer).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")
    return CustomerOut.model_validate(cust)


def get_customer_risk_profile(
    db: Session, customer_id: int, demo_sid: Optional[str] = None
) -> CustomerRiskProfile:
    cust = db.query(Customer).options(joinedload(Customer.accounts)).filter(Customer.id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    tx_q = (
        db.query(Transaction)
        .options(joinedload(Transaction.risk_assessment))
        .filter(Transaction.customer_id == customer_id)
    )
    if demo_sid:
        tx_q = tx_q.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    txns = tx_q.order_by(desc(Transaction.occurred_at)).all()

    total_tx = len(txns)
    total_spend = sum((t.amount for t in txns), Decimal("0.00"))
    avg_tx = (total_spend / total_tx).quantize(Decimal("0.01")) if total_tx > 0 else Decimal("0.00")
    max_tx = max((t.amount for t in txns), default=Decimal("0.00"))
    flagged_cnt = sum(1 for t in txns if t.risk_assessment and t.risk_assessment.is_flagged)

    device_counts = Counter(t.device_id for t in txns)
    known_devices = set(json.loads(cust.known_devices_json or "[]"))
    freq_devices = [
        {"device_id": dev, "count": cnt, "is_known": dev in known_devices}
        for dev, cnt in device_counts.most_common(6)
    ]

    city_counts = Counter(f"{t.city}, {t.country}" for t in txns)
    common_locations = [{"location": loc, "count": cnt} for loc, cnt in city_counts.most_common(6)]

    channel_counts = Counter(t.channel for t in txns)
    channel_breakdown = [{"channel": ch, "count": cnt} for ch, cnt in channel_counts.most_common()]

    alerts_q = db.query(FraudAlert).filter(FraudAlert.customer_id == customer_id)
    if demo_sid:
        alerts_q = alerts_q.filter(or_(FraudAlert.demo_session_id.is_(None), FraudAlert.demo_session_id == demo_sid))
    alerts = alerts_q.order_by(desc(FraudAlert.created_at)).limit(10).all()
    open_alerts = sum(1 for a in alerts if a.status in {AlertStatus.OPEN.value, AlertStatus.UNDER_REVIEW.value})
    confirmed_fraud = sum(1 for a in alerts if a.status == AlertStatus.CONFIRMED_FRAUD.value)

    recent_alerts = [
        {
            "id": a.id,
            "alert_ref": a.alert_ref,
            "risk_score": a.risk_score,
            "risk_level": a.risk_level,
            "status": a.status,
            "created_at": a.created_at,
        }
        for a in alerts
    ]

    recent_transactions = [
        {
            "id": t.id,
            "transaction_ref": t.transaction_ref,
            "amount": t.amount,
            "channel": t.channel,
            "merchant_name": t.merchant_name,
            "city": t.city,
            "status": t.status,
            "occurred_at": t.occurred_at,
            "risk_score": t.risk_assessment.risk_score if t.risk_assessment else 0,
            "risk_level": t.risk_assessment.risk_level if t.risk_assessment else "LOW",
        }
        for t in txns[:10]
    ]

    return CustomerRiskProfile(
        customer=CustomerOut.model_validate(cust),
        accounts=[AccountOut.model_validate(a) for a in cust.accounts],
        total_transactions=total_tx,
        total_spend=total_spend,
        average_transaction_amount=avg_tx,
        max_transaction_amount=max_tx,
        flagged_transactions=flagged_cnt,
        open_alerts=open_alerts,
        confirmed_fraud_count=confirmed_fraud,
        frequently_used_devices=freq_devices,
        common_locations=common_locations,
        channel_breakdown=channel_breakdown,
        recent_alerts=recent_alerts,
        recent_transactions=recent_transactions,
        last_transaction_at=txns[0].occurred_at if txns else None,
    )
