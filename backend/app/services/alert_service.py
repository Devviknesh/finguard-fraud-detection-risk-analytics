from datetime import datetime, timezone
from typing import Dict, Optional

from fastapi import HTTPException, status
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.models.alert import AlertStatus, DemoAlertOverride, FraudAlert, InvestigationNote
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


def _overrides_map(db: Session, demo_sid: Optional[str]) -> Dict[int, DemoAlertOverride]:
    if not demo_sid:
        return {}
    rows = db.query(DemoAlertOverride).filter(DemoAlertOverride.demo_session_id == demo_sid).all()
    return {r.alert_id: r for r in rows}


def _to_alert_item(alert: FraudAlert, override: Optional[DemoAlertOverride] = None) -> FraudAlertListItem:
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
        status=override.status if override else alert.status,
        assigned_to_user_id=alert.assigned_to_user_id,
        assigned_to_name=alert.assigned_to.full_name if alert.assigned_to else None,
        resolution_reason=override.resolution_reason if override else alert.resolution_reason,
        created_at=alert.created_at,
        updated_at=override.updated_at if override else alert.updated_at,
    )


def list_alerts(
    db: Session,
    *,
    status_filter: Optional[str] = None,
    risk_level: Optional[str] = None,
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    demo_sid: Optional[str] = None,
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
    if demo_sid:
        query = query.filter(or_(FraudAlert.demo_session_id.is_(None), FraudAlert.demo_session_id == demo_sid))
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

    overrides = _overrides_map(db, demo_sid)
    if status_filter:
        st_upper = status_filter.upper()
        if overrides:
            all_rows = query.order_by(desc(FraudAlert.created_at), desc(FraudAlert.id)).all()
            filtered = [r for r in all_rows if (overrides[r.id].status if r.id in overrides else r.status) == st_upper]
            total = len(filtered)
            rows = filtered[(page - 1) * page_size : page * page_size]
            return FraudAlertListResponse(
                items=[_to_alert_item(r, overrides.get(r.id)) for r in rows],
                total=total,
                page=page,
                page_size=page_size,
            )
        query = query.filter(FraudAlert.status == st_upper)

    total = query.count()
    rows = (
        query.order_by(desc(FraudAlert.created_at), desc(FraudAlert.id))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return FraudAlertListResponse(
        items=[_to_alert_item(r, overrides.get(r.id)) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


def get_alert_detail(db: Session, alert_id: int, demo_sid: Optional[str] = None) -> FraudAlertDetail:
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
    if not alert or (demo_sid and alert.demo_session_id is not None and alert.demo_session_id != demo_sid):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    override = None
    if demo_sid:
        override = (
            db.query(DemoAlertOverride)
            .filter(DemoAlertOverride.demo_session_id == demo_sid, DemoAlertOverride.alert_id == alert.id)
            .first()
        )

    base = _to_alert_item(alert, override)
    ra = alert.transaction.risk_assessment
    visible_notes = [
        n for n in alert.notes if (not demo_sid or n.demo_session_id is None or n.demo_session_id == demo_sid)
    ]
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
            for n in visible_notes
        ],
    )


def update_alert_status(
    db: Session,
    alert_id: int,
    payload: AlertStatusUpdateRequest,
    current_user: User,
    ip_address: str,
    demo_sid: Optional[str] = None,
) -> FraudAlertDetail:
    alert = db.query(FraudAlert).filter(FraudAlert.id == alert_id).first()
    if not alert or (demo_sid and alert.demo_session_id is not None and alert.demo_session_id != demo_sid):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    if payload.assigned_to_user_id is not None:
        assignee = db.query(User).filter(User.id == payload.assigned_to_user_id).first()
        if not assignee:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned user not found")

    now = datetime.now(timezone.utc)
    is_resolved = payload.status in {
        AlertStatus.CONFIRMED_FRAUD.value,
        AlertStatus.FALSE_POSITIVE.value,
        AlertStatus.RESOLVED.value,
    }

    # If a demo session edits a shared baseline alert, keep the change isolated in DemoAlertOverride
    if demo_sid and alert.demo_session_id is None:
        existing_ov = (
            db.query(DemoAlertOverride)
            .filter(DemoAlertOverride.demo_session_id == demo_sid, DemoAlertOverride.alert_id == alert.id)
            .first()
        )
        prev_state = {
            "status": existing_ov.status if existing_ov else alert.status,
            "resolution_reason": existing_ov.resolution_reason if existing_ov else alert.resolution_reason,
        }
        if existing_ov:
            existing_ov.status = payload.status
            if payload.resolution_reason is not None:
                existing_ov.resolution_reason = payload.resolution_reason
            existing_ov.updated_at = now
            if is_resolved:
                existing_ov.resolved_at = now
        else:
            db.add(
                DemoAlertOverride(
                    demo_session_id=demo_sid,
                    alert_id=alert.id,
                    status=payload.status,
                    resolution_reason=payload.resolution_reason,
                    updated_at=now,
                    resolved_at=now if is_resolved else None,
                )
            )
        new_state = {"status": payload.status, "resolution_reason": payload.resolution_reason}
    else:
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
        alert.updated_at = now
        if is_resolved:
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
        details=f"Investigation status changed from {prev_state['status']} to {payload.status}",
        demo_session_id=demo_sid,
    )
    db.commit()
    return get_alert_detail(db, alert_id, demo_sid=demo_sid)


def add_alert_note(
    db: Session,
    alert_id: int,
    payload: AlertNoteCreateRequest,
    current_user: User,
    ip_address: str,
    demo_sid: Optional[str] = None,
) -> InvestigationNoteOut:
    alert = db.query(FraudAlert).filter(FraudAlert.id == alert_id).first()
    if not alert or (demo_sid and alert.demo_session_id is not None and alert.demo_session_id != demo_sid):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fraud alert not found")

    note = InvestigationNote(
        alert_id=alert.id,
        author_user_id=current_user.id,
        note_text=payload.note_text.strip(),
        demo_session_id=demo_sid,
    )
    db.add(note)
    if not (demo_sid and alert.demo_session_id is None):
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
        demo_session_id=demo_sid,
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
