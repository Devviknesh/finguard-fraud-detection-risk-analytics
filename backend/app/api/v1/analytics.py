from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_demo_session_id
from app.models.user import User
from app.schemas.analytics import DashboardSummaryResponse, ModelPerformanceResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Risk Analytics"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_summary(
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return analytics_service.get_dashboard_summary(
        db, start_date=start_date, end_date=end_date, risk_level=risk_level, demo_sid=demo_sid
    )


@router.get("/transactions")
def get_transaction_analytics(
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return analytics_service.get_transaction_analytics(
        db, start_date=start_date, end_date=end_date, demo_sid=demo_sid
    )


@router.get("/risk-distribution")
def get_risk_distribution(
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return analytics_service.get_risk_distribution(
        db, start_date=start_date, end_date=end_date, demo_sid=demo_sid
    )


@router.get("/fraud-trends")
def get_fraud_trends(
    start_date: Optional[datetime] = Query(default=None),
    end_date: Optional[datetime] = Query(default=None),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return analytics_service.get_fraud_trends(
        db, start_date=start_date, end_date=end_date, demo_sid=demo_sid
    )


@router.get("/model-performance", response_model=ModelPerformanceResponse)
def get_model_performance(
    _current_user: User = Depends(get_current_user),
):
    return analytics_service.get_model_performance()
