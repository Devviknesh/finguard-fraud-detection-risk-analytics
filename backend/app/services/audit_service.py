from datetime import datetime, timezone
import json
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.user import User


def _serialize_value(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return value
    return json.dumps(value, default=str)


def record_audit_log(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user: Optional[User] = None,
    user_email: Optional[str] = None,
    user_role: Optional[str] = None,
    previous_value: Any = None,
    updated_value: Any = None,
    ip_address: Optional[str] = None,
    details: Optional[str] = None,
    demo_session_id: Optional[str] = None,
    commit: bool = False,
) -> AuditLog:
    """Append an audit log entry. Never store passwords, tokens, or secrets."""
    entry = AuditLog(
        user_id=user.id if user else None,
        user_email=user.email if user else user_email,
        user_role=user.role if user else user_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        previous_value=_serialize_value(previous_value),
        updated_value=_serialize_value(updated_value),
        ip_address=ip_address,
        details=details,
        demo_session_id=demo_session_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
