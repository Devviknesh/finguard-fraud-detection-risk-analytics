from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class InvestigationNoteOut(BaseModel):
    id: int
    alert_id: int
    author_user_id: Optional[int] = None
    author_name: Optional[str] = None
    author_email: Optional[str] = None
    note_text: str
    created_at: datetime


class FraudAlertListItem(BaseModel):
    id: int
    alert_ref: str
    transaction_id: int
    transaction_ref: str
    customer_id: int
    customer_code: str
    customer_name: str
    amount: Decimal
    currency: str
    channel: str
    city: str
    occurred_at: datetime
    risk_score: int
    risk_level: str
    status: str
    assigned_to_user_id: Optional[int] = None
    assigned_to_name: Optional[str] = None
    resolution_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class FraudAlertDetail(FraudAlertListItem):
    explanation_summary: str
    recommended_action: str
    ml_anomaly_score: float
    ml_is_anomaly: bool
    factors: List[dict]
    notes: List[InvestigationNoteOut]


class FraudAlertListResponse(BaseModel):
    items: List[FraudAlertListItem]
    total: int
    page: int
    page_size: int


class AlertStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(OPEN|UNDER_REVIEW|CONFIRMED_FRAUD|FALSE_POSITIVE|RESOLVED)$")
    assigned_to_user_id: Optional[int] = None
    resolution_reason: Optional[str] = Field(default=None, max_length=500)


class AlertNoteCreateRequest(BaseModel):
    note_text: str = Field(min_length=2, max_length=2000)
