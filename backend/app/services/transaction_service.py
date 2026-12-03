from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Dict, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.alert import AlertStatus, DemoAlertOverride, FraudAlert
from app.models.customer import Account, Customer
from app.models.risk import RiskAssessment, RiskFactor
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import (
    RiskAssessmentOut,
    RiskFactorOut,
    TransactionDetailResponse,
    TransactionListItem,
    TransactionListResponse,
    TransactionSimulateRequest,
    TransactionSimulateResponse,
)
from app.services.audit_service import record_audit_log
from app.services.ml_engine import score_single_transaction_ml
from app.services.risk_engine import (
    build_candidate_context,
    ensure_utc,
    evaluate_transaction_rules,
    load_active_rules_map,
    load_customer_prior_history,
)

CITY_COORDINATES: Dict[str, Tuple[float, float, str]] = {
    "Mumbai": (19.0760, 72.8777, "India"),
    "Delhi": (28.7041, 77.1025, "India"),
    "Bengaluru": (12.9716, 77.5946, "India"),
    "Hyderabad": (17.3850, 78.4867, "India"),
    "Chennai": (13.0827, 80.2707, "India"),
    "Pune": (18.5204, 73.8567, "India"),
    "Kolkata": (22.5726, 88.3639, "India"),
    "Ahmedabad": (23.0225, 72.5714, "India"),
    "Jaipur": (26.9124, 75.7873, "India"),
    "Kochi": (9.9312, 76.2673, "India"),
    "Chandigarh": (30.7333, 76.7794, "India"),
    "Lucknow": (26.8467, 80.9462, "India"),
    "Surat": (21.1702, 72.8311, "India"),
    "Indore": (22.7196, 75.8577, "India"),
    "Nagpur": (21.1458, 79.0882, "India"),
    "Dubai": (25.2048, 55.2708, "UAE"),
    "Singapore": (1.3521, 103.8198, "Singapore"),
    "London": (51.5072, -0.1276, "UK"),
}


def resolve_city_coordinates(city: str, country: str) -> Tuple[float, float, str]:
    for known_city, coords in CITY_COORDINATES.items():
        if known_city.lower() == city.strip().lower():
            return coords[0], coords[1], country or coords[2]
    # Deterministic fallback hash within India bounds
    h = sum(ord(c) for c in city)
    return 19.0 + (h % 10) * 0.5, 73.0 + (h % 12) * 0.5, country or "India"


def _to_list_item(tx: Transaction, alert_status_override: Optional[str] = None) -> TransactionListItem:
    ra = tx.risk_assessment
    fa = tx.fraud_alert
    return TransactionListItem(
        id=tx.id,
        transaction_ref=tx.transaction_ref,
        customer_id=tx.customer_id,
        customer_code=tx.customer.customer_code,
        customer_name=tx.customer.full_name,
        account_number_masked=tx.account.account_number_masked,
        amount=tx.amount,
        currency=tx.currency,
        transaction_type=tx.transaction_type,
        channel=tx.channel,
        merchant_name=tx.merchant_name,
        merchant_category=tx.merchant_category,
        city=tx.city,
        country=tx.country,
        device_id=tx.device_id,
        status=tx.status,
        occurred_at=tx.occurred_at,
        is_simulated=tx.is_simulated,
        risk_score=ra.risk_score if ra else 0,
        risk_level=ra.risk_level if ra else "LOW",
        is_flagged=ra.is_flagged if ra else False,
        ml_is_anomaly=ra.ml_is_anomaly if ra else False,
        alert_status=alert_status_override or (fa.status if fa else None),
        alert_id=fa.id if fa else None,
    )


def _demo_overrides_map(db: Session, demo_sid: Optional[str]) -> Dict[int, str]:
    if not demo_sid:
        return {}
    rows = db.query(DemoAlertOverride.alert_id, DemoAlertOverride.status).filter(
        DemoAlertOverride.demo_session_id == demo_sid
    ).all()
    return {aid: st for aid, st in rows}


def list_transactions(
    db: Session,
    *,
    search: Optional[str] = None,
    risk_level: Optional[str] = None,
    channel: Optional[str] = None,
    city: Optional[str] = None,
    review_status: Optional[str] = None,
    min_amount: Optional[Decimal] = None,
    max_amount: Optional[Decimal] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    sort_by: str = "occurred_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
    demo_sid: Optional[str] = None,
) -> TransactionListResponse:
    query = (
        db.query(Transaction)
        .join(Transaction.customer)
        .join(Transaction.account)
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

    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Transaction.transaction_ref.ilike(term),
                Customer.full_name.ilike(term),
                Customer.customer_code.ilike(term),
                Transaction.merchant_name.ilike(term),
                Transaction.city.ilike(term),
            )
        )
    if risk_level:
        query = query.filter(RiskAssessment.risk_level == risk_level.upper())
    if channel:
        query = query.filter(Transaction.channel == channel.upper())
    if city:
        query = query.filter(Transaction.city.ilike(f"%{city.strip()}%"))
    if review_status:
        if review_status.upper() == "NONE":
            query = query.filter(FraudAlert.id.is_(None))
        else:
            query = query.filter(FraudAlert.status == review_status.upper())
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)
    if start_date is not None:
        query = query.filter(Transaction.occurred_at >= ensure_utc(start_date))
    if end_date is not None:
        query = query.filter(Transaction.occurred_at <= ensure_utc(end_date))

    total = query.count()

    sort_col_map = {
        "occurred_at": Transaction.occurred_at,
        "amount": Transaction.amount,
        "risk_score": RiskAssessment.risk_score,
        "transaction_ref": Transaction.transaction_ref,
    }
    sort_col = sort_col_map.get(sort_by, Transaction.occurred_at)
    order_fn = desc if sort_dir.lower() == "desc" else asc

    rows = (
        query.order_by(order_fn(sort_col), desc(Transaction.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    overrides = _demo_overrides_map(db, demo_sid)
    return TransactionListResponse(
        items=[_to_list_item(r, overrides.get(r.fraud_alert.id) if r.fraud_alert else None) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_transaction_detail(
    db: Session, transaction_id: int, demo_sid: Optional[str] = None
) -> TransactionDetailResponse:
    tx = (
        db.query(Transaction)
        .options(
            joinedload(Transaction.customer),
            joinedload(Transaction.account),
            joinedload(Transaction.risk_assessment).joinedload(RiskAssessment.factors),
            joinedload(Transaction.fraud_alert),
        )
        .filter(Transaction.id == transaction_id)
        .first()
    )
    if not tx or (demo_sid and tx.demo_session_id is not None and tx.demo_session_id != demo_sid):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    prior_q = db.query(
        func.count(Transaction.id),
        func.coalesce(func.avg(Transaction.amount), 0),
    ).filter(Transaction.customer_id == tx.customer_id, Transaction.occurred_at < tx.occurred_at)
    if demo_sid:
        prior_q = prior_q.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    prior_stats = prior_q.first()
    prior_count = int(prior_stats[0] or 0)
    avg_amt = Decimal(str(round(float(prior_stats[1] or 0), 2)))

    rel_q = (
        db.query(Transaction)
        .options(
            joinedload(Transaction.customer),
            joinedload(Transaction.account),
            joinedload(Transaction.risk_assessment),
            joinedload(Transaction.fraud_alert),
        )
        .filter(Transaction.customer_id == tx.customer_id, Transaction.id != tx.id)
    )
    if demo_sid:
        rel_q = rel_q.filter(or_(Transaction.demo_session_id.is_(None), Transaction.demo_session_id == demo_sid))
    related = rel_q.order_by(Transaction.occurred_at.desc()).limit(8).all()

    ra = tx.risk_assessment
    ra_out = RiskAssessmentOut(
        risk_score=ra.risk_score if ra else 0,
        risk_level=ra.risk_level if ra else "LOW",
        rule_version=ra.rule_version if ra else "v1.0.0",
        is_flagged=ra.is_flagged if ra else False,
        ml_anomaly_score=ra.ml_anomaly_score if ra else 0.0,
        ml_is_anomaly=ra.ml_is_anomaly if ra else False,
        recommended_action=ra.recommended_action if ra else "Standard processing.",
        explanation_summary=ra.explanation_summary if ra else "",
        evaluated_at=ra.evaluated_at if ra else tx.created_at,
        factors=[
            RiskFactorOut(
                id=f.id,
                rule_code=f.rule_code,
                factor_name=f.factor_name,
                points=f.points,
                evidence=f.evidence,
            )
            for f in (ra.factors if ra else [])
        ],
    )

    alert_dict = None
    overrides = _demo_overrides_map(db, demo_sid)
    if tx.fraud_alert:
        alert_dict = {
            "id": tx.fraud_alert.id,
            "alert_ref": tx.fraud_alert.alert_ref,
            "status": overrides.get(tx.fraud_alert.id, tx.fraud_alert.status),
            "risk_score": tx.fraud_alert.risk_score,
            "risk_level": tx.fraud_alert.risk_level,
            "resolution_reason": tx.fraud_alert.resolution_reason,
            "created_at": tx.fraud_alert.created_at,
        }

    return TransactionDetailResponse(
        id=tx.id,
        transaction_ref=tx.transaction_ref,
        customer_id=tx.customer_id,
        customer_code=tx.customer.customer_code,
        customer_name=tx.customer.full_name,
        customer_city=tx.customer.city,
        customer_segment=tx.customer.segment,
        account_number_masked=tx.account.account_number_masked,
        amount=tx.amount,
        currency=tx.currency,
        transaction_type=tx.transaction_type,
        channel=tx.channel,
        merchant_name=tx.merchant_name,
        merchant_category=tx.merchant_category,
        city=tx.city,
        country=tx.country,
        latitude=tx.latitude,
        longitude=tx.longitude,
        device_id=tx.device_id,
        status=tx.status,
        occurred_at=tx.occurred_at,
        is_simulated=tx.is_simulated,
        risk_assessment=ra_out,
        customer_avg_amount=avg_amt,
        customer_tx_count_before=prior_count,
        related_transactions=[_to_list_item(r) for r in related],
        alert=alert_dict,
    )


def simulate_transaction(
    db: Session,
    payload: TransactionSimulateRequest,
    current_user: User,
    ip_address: str,
    demo_sid: Optional[str] = None,
) -> TransactionSimulateResponse:
    settings = get_settings()

    if current_user.is_demo:
        # Per-session simulation cap (30 per demo session)
        if demo_sid:
            sess_count = (
                db.query(func.count(Transaction.id))
                .filter(Transaction.is_simulated.is_(True), Transaction.demo_session_id == demo_sid)
                .scalar()
                or 0
            )
            if sess_count >= 30:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Session simulation cap (30) reached. Start a new browser session to reset.",
                )

        # Global demo DB growth protection: prune oldest simulated records (>1h old) if exceeding MAX_DEMO_SIMULATIONS
        sim_count = db.query(func.count(Transaction.id)).filter(Transaction.is_simulated.is_(True)).scalar() or 0
        if sim_count >= settings.MAX_DEMO_SIMULATIONS:
            cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
            old_ids = [
                r[0]
                for r in db.query(Transaction.id)
                .filter(Transaction.is_simulated.is_(True), Transaction.created_at < cutoff)
                .order_by(Transaction.created_at.asc())
                .limit(50)
                .all()
            ]
            if old_ids:
                db.query(Transaction).filter(Transaction.id.in_(old_ids)).delete(synchronize_session=False)
                db.commit()
            else:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Global demo simulation cap ({settings.MAX_DEMO_SIMULATIONS}) reached. Try again shortly.",
                )

    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    account = db.query(Account).filter(Account.customer_id == customer.id).order_by(Account.id.asc()).first()
    if not account:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Customer has no active account")

    occurred_at = ensure_utc(payload.occurred_at or datetime.now(timezone.utc))
    lat, lon, country = resolve_city_coordinates(payload.city, payload.country)

    rules_map, alert_threshold, version_tag = load_active_rules_map(db)
    prior_history = [
        h
        for h in load_customer_prior_history(db, customer.id, occurred_at, demo_sid=demo_sid)
    ]
    candidate_ctx = build_candidate_context(
        customer,
        amount=payload.amount,
        city=payload.city,
        country=country,
        latitude=lat,
        longitude=lon,
        device_id=payload.device_id,
        merchant_category=payload.merchant_category,
        status=payload.status,
        occurred_at=occurred_at,
    )

    eval_res = evaluate_transaction_rules(
        candidate_ctx,
        prior_history,
        rules_map,
        alert_threshold=alert_threshold,
        rule_version=version_tag,
    )
    ml_score, ml_anomaly = score_single_transaction_ml(eval_res.ml_features)

    next_seq = (db.query(func.max(Transaction.id)).scalar() or 0) + 1
    tx_ref = f"TXN-SIM-{next_seq:06d}"

    tx = Transaction(
        transaction_ref=tx_ref,
        customer_id=customer.id,
        account_id=account.id,
        amount=payload.amount,
        currency="INR",
        transaction_type=payload.transaction_type,
        channel=payload.channel,
        merchant_name=payload.merchant_name,
        merchant_category=payload.merchant_category,
        city=payload.city,
        country=country,
        latitude=Decimal(f"{lat:.6f}"),
        longitude=Decimal(f"{lon:.6f}"),
        device_id=payload.device_id,
        status=payload.status,
        occurred_at=occurred_at,
        is_simulated=True,
        demo_session_id=demo_sid,
        is_synthetic_fraud=False,
        fraud_scenario="SIMULATED_BY_USER",
    )
    db.add(tx)
    db.flush()

    ra = RiskAssessment(
        transaction_id=tx.id,
        risk_score=eval_res.risk_score,
        risk_level=eval_res.risk_level,
        rule_version=eval_res.rule_version,
        is_flagged=eval_res.is_flagged,
        ml_anomaly_score=ml_score,
        ml_is_anomaly=ml_anomaly,
        recommended_action=eval_res.recommended_action,
        explanation_summary=eval_res.explanation_summary,
        evaluated_at=datetime.now(timezone.utc),
    )
    db.add(ra)
    db.flush()

    for f in eval_res.factors:
        db.add(
            RiskFactor(
                assessment_id=ra.id,
                rule_code=f.rule_code,
                factor_name=f.factor_name,
                points=f.points,
                evidence=f.evidence,
            )
        )

    alert_obj = None
    alert_dict = None
    if eval_res.is_flagged:
        next_alert_seq = (db.query(func.max(FraudAlert.id)).scalar() or 0) + 1
        alert_obj = FraudAlert(
            alert_ref=f"ALT-SIM-{next_alert_seq:06d}",
            transaction_id=tx.id,
            customer_id=customer.id,
            risk_score=eval_res.risk_score,
            risk_level=eval_res.risk_level,
            status=AlertStatus.OPEN.value,
            demo_session_id=demo_sid,
        )
        db.add(alert_obj)
        db.flush()
        alert_dict = {
            "id": alert_obj.id,
            "alert_ref": alert_obj.alert_ref,
            "status": alert_obj.status,
            "risk_score": alert_obj.risk_score,
            "risk_level": alert_obj.risk_level,
        }
        record_audit_log(
            db,
            user=current_user,
            action="FRAUD_ALERT_CREATED",
            resource_type="fraud_alert",
            resource_id=alert_obj.alert_ref,
            updated_value={"status": alert_obj.status, "risk_score": alert_obj.risk_score},
            ip_address=ip_address,
            details=f"Auto-generated from simulated transaction {tx_ref}",
            demo_session_id=demo_sid,
        )

    record_audit_log(
        db,
        user=current_user,
        action="TRANSACTION_SIMULATED",
        resource_type="transaction",
        resource_id=tx.transaction_ref,
        updated_value={"amount": str(tx.amount), "risk_score": eval_res.risk_score, "risk_level": eval_res.risk_level},
        ip_address=ip_address,
        details=f"Simulated {tx.channel} transaction for customer {customer.customer_code}",
        demo_session_id=demo_sid,
    )

    db.commit()
    db.refresh(tx)

    tx_loaded = (
        db.query(Transaction)
        .options(
            joinedload(Transaction.customer),
            joinedload(Transaction.account),
            joinedload(Transaction.risk_assessment).joinedload(RiskAssessment.factors),
            joinedload(Transaction.fraud_alert),
        )
        .filter(Transaction.id == tx.id)
        .first()
    )

    ra_out = RiskAssessmentOut(
        risk_score=ra.risk_score,
        risk_level=ra.risk_level,
        rule_version=ra.rule_version,
        is_flagged=ra.is_flagged,
        ml_anomaly_score=ra.ml_anomaly_score,
        ml_is_anomaly=ra.ml_is_anomaly,
        recommended_action=ra.recommended_action,
        explanation_summary=ra.explanation_summary,
        evaluated_at=ra.evaluated_at,
        factors=[
            RiskFactorOut(
                id=f.id,
                rule_code=f.rule_code,
                factor_name=f.factor_name,
                points=f.points,
                evidence=f.evidence,
            )
            for f in tx_loaded.risk_assessment.factors
        ],
    )

    return TransactionSimulateResponse(
        transaction=_to_list_item(tx_loaded),
        risk_assessment=ra_out,
        alert_created=alert_obj is not None,
        alert=alert_dict,
    )
