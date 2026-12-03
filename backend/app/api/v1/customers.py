from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_demo_session_id
from app.models.user import User
from app.schemas.customer import CustomerListResponse, CustomerOut, CustomerRiskProfile
from app.services import customer_service

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", response_model=CustomerListResponse)
def list_customers(
    search: Optional[str] = Query(default=None),
    risk_tier: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return customer_service.list_customers(
        db,
        search=search,
        risk_tier=risk_tier,
        city=city,
        segment=segment,
        page=page,
        page_size=page_size,
    )


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    return customer_service.get_customer_detail(db, customer_id)


@router.get("/{customer_id}/risk-profile", response_model=CustomerRiskProfile)
def get_customer_risk_profile(
    customer_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    return customer_service.get_customer_risk_profile(db, customer_id, demo_sid=demo_sid)
