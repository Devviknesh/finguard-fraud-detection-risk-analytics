from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class AccountOut(BaseModel):
    id: int
    account_number_masked: str
    account_type: str
    balance: Decimal
    currency: str
    status: str

    model_config = {"from_attributes": True}


class CustomerOut(BaseModel):
    id: int
    customer_code: str
    full_name: str
    email: str
    phone_masked: str
    city: str
    country: str
    segment: str
    risk_tier: str
    typical_monthly_income: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


class CustomerListResponse(BaseModel):
    items: List[CustomerOut]
    total: int
    page: int
    page_size: int


class CustomerRiskProfile(BaseModel):
    customer: CustomerOut
    accounts: List[AccountOut]
    total_transactions: int
    total_spend: Decimal
    average_transaction_amount: Decimal
    max_transaction_amount: Decimal
    flagged_transactions: int
    open_alerts: int
    confirmed_fraud_count: int
    frequently_used_devices: List[dict]
    common_locations: List[dict]
    channel_breakdown: List[dict]
    recent_alerts: List[dict]
    recent_transactions: List[dict]
    last_transaction_at: Optional[datetime] = None
