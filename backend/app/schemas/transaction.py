from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class RiskFactorOut(BaseModel):
    id: Optional[int] = None
    rule_code: str
    factor_name: str
    points: int
    evidence: str

    model_config = {"from_attributes": True}


class RiskAssessmentOut(BaseModel):
    risk_score: int
    risk_level: str
    rule_version: str
    is_flagged: bool
    ml_anomaly_score: float
    ml_is_anomaly: bool
    recommended_action: str
    explanation_summary: str
    evaluated_at: datetime
    factors: List[RiskFactorOut] = []

    model_config = {"from_attributes": True}


class TransactionListItem(BaseModel):
    id: int
    transaction_ref: str
    customer_id: int
    customer_code: str
    customer_name: str
    account_number_masked: str
    amount: Decimal
    currency: str
    transaction_type: str
    channel: str
    merchant_name: str
    merchant_category: str
    city: str
    country: str
    device_id: str
    status: str
    occurred_at: datetime
    is_simulated: bool
    risk_score: int
    risk_level: str
    is_flagged: bool
    ml_is_anomaly: bool
    alert_status: Optional[str] = None
    alert_id: Optional[int] = None


class TransactionListResponse(BaseModel):
    items: List[TransactionListItem]
    total: int
    page: int
    page_size: int


class TransactionDetailResponse(BaseModel):
    id: int
    transaction_ref: str
    customer_id: int
    customer_code: str
    customer_name: str
    customer_city: str
    customer_segment: str
    account_number_masked: str
    amount: Decimal
    currency: str
    transaction_type: str
    channel: str
    merchant_name: str
    merchant_category: str
    city: str
    country: str
    latitude: Decimal
    longitude: Decimal
    device_id: str
    status: str
    occurred_at: datetime
    is_simulated: bool
    risk_assessment: RiskAssessmentOut
    customer_avg_amount: Decimal
    customer_tx_count_before: int
    related_transactions: List[TransactionListItem]
    alert: Optional[dict] = None


class TransactionSimulateRequest(BaseModel):
    customer_id: int
    amount: Decimal = Field(gt=0, le=Decimal("50000000.00"))
    transaction_type: str = Field(default="PURCHASE", pattern="^(PURCHASE|TRANSFER|WITHDRAWAL|BILL_PAYMENT|P2P)$")
    channel: str = Field(
        default="UPI",
        pattern="^(UPI|DEBIT_CARD|CREDIT_CARD|ATM_WITHDRAWAL|IMPS|NEFT|ONLINE_BANKING)$",
    )
    merchant_name: str = Field(default="Simulated Merchant", min_length=2, max_length=120)
    merchant_category: str = Field(default="Retail & Groceries", min_length=2, max_length=80)
    city: str = Field(default="Mumbai", min_length=2, max_length=80)
    country: str = Field(default="India", min_length=2, max_length=80)
    device_id: str = Field(default="DEV-SIM-001", min_length=3, max_length=64)
    status: str = Field(default="SUCCESS", pattern="^(SUCCESS|FAILED)$")
    occurred_at: Optional[datetime] = None


class TransactionSimulateResponse(BaseModel):
    transaction: TransactionListItem
    risk_assessment: RiskAssessmentOut
    alert_created: bool
    alert: Optional[dict] = None
    disclaimer: str = (
        "Risk score is a heuristic indicator for portfolio simulation only, not a calibrated probability of fraud or live payment block."
    )
