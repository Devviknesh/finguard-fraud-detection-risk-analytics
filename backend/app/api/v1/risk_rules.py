from datetime import datetime, timezone
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import enforce_non_demo_user, get_client_ip, get_current_user, require_roles
from app.models.risk import RiskConfigVersion, RiskRule
from app.models.user import User, UserRole
from app.schemas.risk import (
    RiskConfigUpdateRequest,
    RiskConfigVersionOut,
    RiskRuleOut,
    RiskRuleUpdateRequest,
)
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/risk-rules", tags=["Risk Rules & Configuration"])


def _rule_to_out(r: RiskRule) -> RiskRuleOut:
    return RiskRuleOut(
        id=r.id,
        rule_code=r.rule_code,
        name=r.name,
        description=r.description,
        weight=r.weight,
        threshold_config=json.loads(r.threshold_config_json or "{}"),
        is_enabled=r.is_enabled,
        version_tag=r.version_tag,
        updated_at=r.updated_at,
    )


@router.get("", response_model=List[RiskRuleOut])
def list_risk_rules(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    rules = db.query(RiskRule).order_by(RiskRule.id.asc()).all()
    return [_rule_to_out(r) for r in rules]


@router.get("/config", response_model=RiskConfigVersionOut)
def get_active_config(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
):
    cfg = (
        db.query(RiskConfigVersion)
        .filter(RiskConfigVersion.is_active.is_(True))
        .order_by(RiskConfigVersion.id.desc())
        .first()
    )
    if not cfg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active risk configuration not found")
    return RiskConfigVersionOut.model_validate(cfg)


@router.patch("/config/threshold", response_model=RiskConfigVersionOut)
def update_alert_threshold(
    payload: RiskConfigUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value)),
):
    enforce_non_demo_user(current_user, "modifying global risk alert thresholds")

    current_cfg = (
        db.query(RiskConfigVersion)
        .filter(RiskConfigVersion.is_active.is_(True))
        .order_by(RiskConfigVersion.id.desc())
        .first()
    )
    prev_val = {"version_tag": current_cfg.version_tag, "alert_threshold": current_cfg.alert_threshold} if current_cfg else None
    if current_cfg:
        current_cfg.is_active = False

    count = db.query(RiskConfigVersion).count()
    new_version = f"v1.{count}.0"
    new_cfg = RiskConfigVersion(
        version_tag=new_version,
        alert_threshold=payload.alert_threshold,
        description=payload.description,
        created_by_user_id=current_user.id,
        is_active=True,
    )
    db.add(new_cfg)
    db.flush()

    record_audit_log(
        db,
        user=current_user,
        action="RISK_THRESHOLD_UPDATED",
        resource_type="risk_config",
        resource_id=new_version,
        previous_value=prev_val,
        updated_value={"version_tag": new_version, "alert_threshold": payload.alert_threshold},
        ip_address=get_client_ip(request),
        details=f"Alert threshold updated to {payload.alert_threshold}",
    )
    db.commit()
    db.refresh(new_cfg)
    return RiskConfigVersionOut.model_validate(new_cfg)


@router.patch("/{rule_id}", response_model=RiskRuleOut)
def update_risk_rule(
    rule_id: int,
    payload: RiskRuleUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value)),
):
    enforce_non_demo_user(current_user, "modifying global risk rule weights or thresholds")

    rule = db.query(RiskRule).filter(RiskRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk rule not found")

    prev = {
        "weight": rule.weight,
        "is_enabled": rule.is_enabled,
        "threshold_config": json.loads(rule.threshold_config_json or "{}"),
    }

    if payload.weight is not None:
        rule.weight = payload.weight
    if payload.is_enabled is not None:
        rule.is_enabled = payload.is_enabled
    if payload.threshold_config is not None:
        rule.threshold_config_json = json.dumps(payload.threshold_config)
    rule.updated_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        user=current_user,
        action="RISK_RULE_UPDATED",
        resource_type="risk_rule",
        resource_id=rule.rule_code,
        previous_value=prev,
        updated_value={
            "weight": rule.weight,
            "is_enabled": rule.is_enabled,
            "threshold_config": json.loads(rule.threshold_config_json or "{}"),
        },
        ip_address=get_client_ip(request),
        details=f"Updated rule {rule.rule_code}",
    )
    db.commit()
    db.refresh(rule)
    return _rule_to_out(rule)
