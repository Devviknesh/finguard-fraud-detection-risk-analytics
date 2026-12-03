from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_demo_session_id, require_roles
from app.models.audit import AuditLog
from app.models.user import User, UserRole
from app.schemas.risk import AuditLogListResponse, AuditLogOut

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=AuditLogListResponse)
def list_audit_logs(
    search: Optional[str] = Query(default=None),
    action: Optional[str] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.AUDITOR.value)),
    demo_sid: str | None = Depends(get_demo_session_id),
):
    query = db.query(AuditLog)
    if demo_sid:
        query = query.filter(or_(AuditLog.demo_session_id.is_(None), AuditLog.demo_session_id == demo_sid))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                AuditLog.user_email.ilike(term),
                AuditLog.action.ilike(term),
                AuditLog.resource_type.ilike(term),
                AuditLog.resource_id.ilike(term),
                AuditLog.details.ilike(term),
            )
        )
    if action:
        query = query.filter(AuditLog.action == action.upper())
    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type.lower())

    total = query.count()
    rows = query.order_by(desc(AuditLog.created_at), desc(AuditLog.id)).offset((page - 1) * page_size).limit(page_size).all()
    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
