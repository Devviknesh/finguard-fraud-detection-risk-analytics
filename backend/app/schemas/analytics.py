from decimal import Decimal
from typing import Any, Dict, List

from pydantic import BaseModel


class DashboardSummaryResponse(BaseModel):
    total_transactions: int
    total_transaction_value: Decimal
    flagged_transactions: int
    high_risk_transactions: int
    critical_risk_transactions: int
    open_fraud_alerts: int
    under_review_alerts: int
    confirmed_synthetic_fraud_cases: int
    false_positive_cases: int
    flagged_transaction_value: Decimal
    alert_threshold: int
    disclaimer: str = (
        "All metrics reflect synthetic banking data. Flagged transaction value represents monitored exposure, not confirmed prevented financial loss."
    )


class TimeSeriesPoint(BaseModel):
    date: str
    total_transactions: int
    flagged_transactions: int
    total_value: Decimal
    flagged_value: Decimal
    alerts_created: int
    confirmed_fraud: int


class CategoryBreakdownItem(BaseModel):
    name: str
    count: int
    flagged_count: int
    total_value: Decimal
    avg_risk_score: float


class ModelPerformanceResponse(BaseModel):
    model_name: str
    dataset_label: str
    total_samples: int
    train_samples: int
    test_samples: int
    fraud_rate_percent: float
    isolation_forest_metrics: Dict[str, Any]
    rule_engine_metrics: Dict[str, Any]
    confusion_matrix: Dict[str, int]
    rule_confusion_matrix: Dict[str, int]
    feature_names: List[str]
    model_limitations: List[str]
    why_isolation_forest: str
    evaluated_at: str
