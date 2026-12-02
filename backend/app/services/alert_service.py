from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.models.alert import AlertStatus, FraudAlert, InvestigationNote
from app.models.customer import Customer
from app.models.risk import RiskAssessment
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.alert import (
    AlertNoteCreateRequest,
    AlertStatusUpdateRequest,
    FraudAlertDetail,
    FraudAlertListItem,
    FraudAlertListResponse,
    InvestigationNoteOut,
)
from app.services.audit_service import record_audit_log


def _to_alert_item(alert: FraudAlert) -> FraudAlertListItem:
    tx = alert.transaction
    return FraudAlertListItem(
        id=alert.id,
        alert_ref=alert.alert_ref,
        transaction_id=alert.transaction_id,
        transaction_ref=tx.transaction_ref,
        customer_id=alert.customer_id,
        customer_code=alert.customer.customer_code,
        customer_name=alert.customer.full_name,
        amount=tx.amount,
        currency=tx.currency,
        channel=tx.channel,
        city=tx.city,
        occurred_at=tx.occurred_at,
        risk_score=alert.risk_score,
        risk_level=alert.risk_level,
        status=alert.status,
        assigned_to_user_id=alert.assigned_to_user_id,
        assigned_to_name=alert.assigned_to.full_name if alert.assigned_to else None,
        resolution_reason=alert.resolution_reason,
        created_at=alert.created_at,
        updated_at=alert.updated_at,
    )


def list_alerts(
    db: Session,
    *,
    status_filter: Optional[str] = None,
    risk_level: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> FraudAlertListResponse:
    query = (
        db.query(FraudAlert)
        .join(FraudAlert.transaction)
        .join(FraudAlert.customer)
        .options(
            joinedload(FraudAlert.transaction),
            joinedload(FraudAlert.customer),
            joinedload(FraudAlert.assigned_to),
        )
    )
    if status_filter:
        query = query.filter(FraudAlert.status == status_filter.upper())
    if risk_level:
        query = query.filter(FraudAlert.risk_level == risk_level.upper())
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                FraudAlert.alert_ref.ilike(term),
                Transaction.transaction_ref.ilike(term),
                Customer.full_name.ilike(term),
                Customer.customer_code.ilike(term),
            )
        )

    total = query.count()
    rows = (
        query.order_by(desc(FraudAlert.created_at), desc(FraudAlert.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return FraudAlertListResponse(
        items=[_to_alert_item(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_alert_detail(db: Session, alert_id: int) -> FraudAlertDetail:
    alert = (
        db.query(FraudAlert)
        .options(
            joinedload(FraudAlert.transaction)
            .joinedload(Transaction.risk_assessment)
            .joinedload(RiskAssessment.factors),
            joinedload(FraudAlert.customer),
            joinedload(FraudAlert.assigned_to),
            joinedload(FraudAlert.notes).joinedload(InvestigationNote.author),
        )
        .filter(FraudAlert.id == alert_id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    base = _to_alert_item(alert)
    ra = alert.transaction.risk_assessment
    return FraudAlertDetail(
        **base.model_dump(),
        explanation_summary=ra.explanation_summary if ra else "",
        recommended_action=ra.recommended_action if ra else "",
        ml_anomaly_score=ra.ml_anomaly_score if ra else 0.0,
        ml_is_anomaly=ra.ml_is_anomaly if ra else False,
        factors=[
            {
                "rule_code": f.rule_code,
                "factor_name": f.factor_name,
                "points": f.points,
                "evidence": f.evidence,
            }
            for f in (ra.factors if ra else [])
        ],
        notes=[
            InvestigationNoteOut(
                id=n.id,
                alert_id=n.alert_id,
                author_user_id=n.author_user_id,
                author_name=n.author.full_name if n.author else "System",
                author_email=n.author.email if n.author else None,
                note_text=n.note_text,
                created_at=n.created_at,
            )
            for n in alert.notes
        ],
    )


def update_alert_status(
    db: Session,
    alert_id: int,
    payload: AlertStatusUpdateRequest,
    current_user: User,
    ip_address: str,
) -> FraudAlertDetail:
    alert = db.query(FraudAlert).filter(FraudAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    if payload.assigned_to_user_id is not None:
        assignee = db.query(User).filter(User.id == payload.assigned_to_user_id).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned user not found")

    prev_state = {
        "status": alert.status,
        "assigned_to_user_id": alert.assigned_to_user_id,
        "resolution_reason": alert.resolution_reason,
    }

    alert.status = payload.status
    if payload.assigned_to_user_id is not None:
        alert.assigned_to_user_id = payload.assigned_to_user_id
    elif alert.assigned_to_user_id is None:
        alert.assigned_to_user_id = current_user.id

    if payload.resolution_reason is not None:
        alert.resolution_reason = payload.resolution_reason

    now = datetime.now(timezone.utc)
    alert.updated_at = now
    if payload.status in {
        AlertStatus.CONFIRMED_FRAUD.value,
        AlertStatus.FALSE_POSITIVE.value,
        AlertStatus.RESOLVED.value,
    }:
        alert.resolved_at = now

    new_state = {
        "status": alert.status,
        "assigned_to_user_id": alert.assigned_to_user_id,
        "resolution_reason": alert.resolution_reason,
    }

    record_audit_log(
        db,
        user=current_user,
        action="ALERT_STATUS_UPDATED",
        resource_type="fraud_alert",
        resource_id=alert.alert_ref,
        previous_value=prev_state,
        updated_value=new_state,
        ip_address=ip_address,
        details=f"Investigation status changed from {prev_state['status']} to {alert.status}",
    )
    db.commit()
    return get_alert_detail(db, alert_id)


def add_alert_note(
    db: Session,
    alert_id: int,
    payload: AlertNoteCreateRequest,
    current_user: User,
    ip_address: str,
) -> InvestigationNoteOut:
    alert = db.query(FraudAlert).filter(FraudAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    note = InvestigationNote(
        alert_id=alert.id,
        author_user_id=current_user.id,
        note_text=payload.note_text.strip(),
    )
    db.add(note)
    alert.updated_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        user=current_user,
        action="INVESTIGATION_NOTE_ADDED",
        resource_type="fraud_alert",
        resource_id=alert.alert_ref,
        updated_value={"note_preview": payload.note_text.strip()[:120]},
        ip_address=ip_address,
        details=f"Added investigation note on {alert.alert_ref}",
    )
    db.commit()
    db.refresh(note)

    return InvestigationNoteOut(
        id=note.id,
        alert_id=note.alert_id,
        author_user_id=current_user.id,
        author_name=current_user.full_name,
        author_email=current_user.email,
        note_text=note.note_text,
        created_at=note.created_at,
    )
