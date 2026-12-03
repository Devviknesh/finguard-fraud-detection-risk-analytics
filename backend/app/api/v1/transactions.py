from datetime import datetime
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user, get_demo_session_id, require_roles
from app.core.security import rate_limiter
from app.models.user import User, UserRole
from app.schemas.transaction import (
    TransactionDetailResponse,
    TransactionListResponse,
    TransactionSimulateRequest,
    TransactionSimulateResponse,
)
from app.services import report_service, transaction_service
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.get("", response_model=TransactionListResponse)
def list_transactions(
    search: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    review_status: Optional[str] = Query(default=None),
    min_amount: Optional[Decimal] = Query(default=None, ge=0),
    max_amount: Optional[Decimal] = Query(default=None, ge=0),
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    sort_by: str = Query(default="occurred_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return transaction_service.list_transactions(
        db,
        search=search,
        risk_level=risk_level,
        channel=channel,
        city=city,
        review_status=review_status,
        min_amount=min_amount,
        max_amount=max_amount,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
        demo_sid=demo_sid,
    )


@router.get("/export")
def export_transactions_csv(
    request: Request,
    risk_level: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    ip = get_client_ip(request)
    if not rate_limiter.check(f"export:{current_user.id}", max_requests=10, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Export rate limit exceeded")

    csv_content = report_service.export_transactions_csv(
        db, risk_level=risk_level, channel=channel, demo_sid=demo_sid
    )
    record_audit_log(
        db,
        user=current_user,
        action="REPORT_EXPORTED",
        resource_type="transaction_export",
        updated_value={"risk_level": risk_level, "channel": channel},
        ip_address=ip,
        details="Exported transactions CSV report",
        demo_session_id=demo_sid,
        commit=True,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="finguard_transactions_report.csv"'},
    )


@router.post("/simulate", response_model=TransactionSimulateResponse, status_code=status.HTTP_201_CREATED)
def simulate_transaction(
    payload: TransactionSimulateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.ANALYST.value)),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    ip = get_client_ip(request)
    if not rate_limiter.check(f"simulate:{current_user.id}", max_requests=30, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Simulation rate limit exceeded")
    return transaction_service.simulate_transaction(db, payload, current_user, ip, demo_sid=demo_sid)


@router.get("/{transaction_id}", response_model=TransactionDetailResponse)
def get_transaction_detail(
    transaction_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return transaction_service.get_transaction_detail(db, transaction_id, demo_sid=demo_sid)
