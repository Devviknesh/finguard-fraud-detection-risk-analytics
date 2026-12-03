from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user, get_demo_session_id, require_roles
from app.core.security import rate_limiter
from app.models.user import User, UserRole
from app.schemas.alert import (
    AlertNoteCreateRequest,
    AlertStatusUpdateRequest,
    FraudAlertDetail,
    FraudAlertListResponse,
    InvestigationNoteOut,
)
from app.services import alert_service, report_service
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/alerts", tags=["Fraud Alerts & Investigation"])


@router.get("", response_model=FraudAlertListResponse)
def list_alerts(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    risk_level: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return alert_service.list_alerts(
        db,
        status_filter=status_filter,
        risk_level=risk_level,
        search=search,
        page=page,
        page_size=page_size,
        demo_sid=demo_sid,
    )


@router.get("/export")
def export_alerts_csv(
    request: Request,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    ip = get_client_ip(request)
    if not rate_limiter.check(f"export:{current_user.id}", max_requests=10, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Export rate limit exceeded")

    csv_content = report_service.export_alerts_csv(db, status_filter=status_filter, demo_sid=demo_sid)
    record_audit_log(
        db,
        user=current_user,
        action="REPORT_EXPORTED",
        resource_type="fraud_alert_export",
        updated_value={"status_filter": status_filter},
        ip_address=ip,
        details="Exported fraud alerts CSV report",
        demo_session_id=demo_sid,
        commit=True,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="finguard_fraud_alerts_report.csv"'},
    )


@router.get("/{alert_id}", response_model=FraudAlertDetail)
def get_alert_detail(
    alert_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return alert_service.get_alert_detail(db, alert_id, demo_sid=demo_sid)


@router.patch("/{alert_id}/status", response_model=FraudAlertDetail)
def update_alert_status(
    alert_id: int,
    payload: AlertStatusUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.ANALYST.value)),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return alert_service.update_alert_status(
        db, alert_id, payload, current_user, get_client_ip(request), demo_sid=demo_sid
    )


@router.post("/{alert_id}/notes", response_model=InvestigationNoteOut, status_code=status.HTTP_201_CREATED)
def add_alert_note(
    alert_id: int,
    payload: AlertNoteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.ANALYST.value)),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return alert_service.add_alert_note(
        db, alert_id, payload, current_user, get_client_ip(request), demo_sid=demo_sid
    )
