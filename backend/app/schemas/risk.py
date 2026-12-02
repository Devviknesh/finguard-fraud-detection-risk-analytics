from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RiskRuleOut(BaseModel):
    id: int
    rule_code: str
    name: str
    description: str
    weight: int
    threshold_config: Dict[str, Any]
    is_enabled: bool
    version_tag: str
    updated_at: datetime


class RiskRuleUpdateRequest(BaseModel):
    weight: Optional[int] = Field(default=None, ge=0, le=100)
    is_enabled: Optional[bool] = None
    threshold_config: Optional[Dict[str, Any]] = None


class RiskConfigUpdateRequest(BaseModel):
    alert_threshold: int = Field(ge=20, le=95)
    description: str = Field(default="Updated alert threshold configuration", min_length=3, max_length=255)


class RiskConfigVersionOut(BaseModel):
    id: int
    version_tag: str
    alert_threshold: int
    description: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    previous_value: Optional[str] = None
    updated_value: Optional[str] = None
    ip_address: Optional[str] = None
    details: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogListResponse(BaseModel):
    items: List[AuditLogOut]
    total: int
    page: int
    page_size: int
