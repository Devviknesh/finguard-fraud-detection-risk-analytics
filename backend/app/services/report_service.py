import csv
import io
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.models.alert import FraudAlert
from app.models.risk import RiskAssessment
from app.models.transaction import Transaction
from app.services.risk_engine import ensure_utc

IST = ZoneInfo("Asia/Kolkata")


def format_ist(dt) -> str:
    return ensure_utc(dt).astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")


def export_transactions_csv(
    db: Session,
    *,
    risk_level: Optional[str] = None,
    channel: Optional[str] = None,
    limit: int = 5000,
    demo_sid: Optional[str] = None,
) -> str:
    query = (
        db.query(Transaction)
        .join(Transaction.customer)
        .outerjoin(Transaction.risk_assessment)
        .outerjoin(Transaction.fraud_alert)
        .options(
            joinedload(Transaction.customer),
            joinedload(Transaction.account),
            joinedload(Transaction.risk_assessment),
            joinedload(Transaction.fraud_alert),
        )
    )
    if demo_sid:
        query = query.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    if risk_level:
        query = query.filter(RiskAssessment.risk_level == risk_level.upper())
    if channel:
        query = query.filter(Transaction.channel == channel.upper())

    rows = query.order_by(desc(Transaction.occurred_at)).limit(limit).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Transaction Ref",
            "Customer Code",
            "Customer Name",
            "Account",
            "Amount (INR)",
            "Currency",
            "Type",
            "Channel",
            "Merchant Name",
            "Merchant Category",
            "City",
            "Country",
            "Device ID",
            "Status",
            "Timestamp (IST)",
            "Risk Score",
            "Risk Level",
            "Flagged",
            "ML Anomaly",
            "Alert Status",
        ]
    )
    for tx in rows:
        ra = tx.risk_assessment
        fa = tx.fraud_alert
        writer.writerow(
            [
                tx.transaction_ref,
                tx.customer.customer_code,
                tx.customer.full_name,
                tx.account.account_number_masked,
                f"{tx.amount:.2f}",
                tx.currency,
                tx.transaction_type,
                tx.channel,
                tx.merchant_name,
                tx.merchant_category,
                tx.city,
                tx.country,
                tx.device_id,
                tx.status,
                format_ist(tx.occurred_at),
                ra.risk_score if ra else 0,
                ra.risk_level if ra else "LOW",
                "Yes" if (ra and ra.is_flagged) else "No",
                "Yes" if (ra and ra.ml_is_anomaly) else "No",
                fa.status if fa else "NONE",
            ]
        )
    return buf.getvalue()


def export_alerts_csv(
    db: Session, *, status_filter: Optional[str] = None, limit: int = 5000, demo_sid: Optional[str] = None
) -> str:
    query = (
        db.query(FraudAlert)
        .options(
            joinedload(FraudAlert.transaction),
            joinedload(FraudAlert.customer),
            joinedload(FraudAlert.assigned_to),
        )
    )
    if demo_sid:
        query = query.filter(or_(FraudAlert.demo_session_id.is_(None), FraudAlert.demo_session_id == demo_sid))
    if status_filter:
        query = query.filter(FraudAlert.status == status_filter.upper())
    rows = query.order_by(desc(FraudAlert.created_at)).limit(limit).all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Alert Ref",
            "Transaction Ref",
            "Customer Code",
            "Customer Name",
            "Amount (INR)",
            "Channel",
            "City",
            "Risk Score",
            "Risk Level",
            "Investigation Status",
            "Assigned Analyst",
            "Resolution Reason",
            "Created At (IST)",
            "Updated At (IST)",
        ]
    )
    for a in rows:
        writer.writerow(
            [
                a.alert_ref,
                a.transaction.transaction_ref,
                a.customer.customer_code,
                a.customer.full_name,
                f"{a.transaction.amount:.2f}",
                a.transaction.channel,
                a.transaction.city,
                a.risk_score,
                a.risk_level,
                a.status,
                a.assigned_to.full_name if a.assigned_to else "Unassigned",
                a.resolution_reason or "",
                format_ist(a.created_at),
                format_ist(a.updated_at),
            ]
        )
    return buf.getvalue()
