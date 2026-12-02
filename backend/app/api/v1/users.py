from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import enforce_non_demo_user, get_client_ip, require_roles
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.schemas.auth import UserCreate, UserSummary, UserUpdate
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/users", tags=["Users & RBAC"])


@router.get("", response_model=List[UserSummary])
def list_users(
    db: Session = Depends(get_db),
    _current_user: User = Depends(require_roles(UserRole.ADMIN.value, UserRole.AUDITOR.value)),
):
    users = db.query(User).order_by(User.id.asc()).all()
    return [UserSummary.model_validate(u) for u in users]


@router.post("", response_model=UserSummary, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value)),
):
    enforce_non_demo_user(current_user, "creating user accounts")
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=True,
        is_demo=False,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        user=current_user,
        action="USER_CREATED",
        resource_type="user",
        resource_id=str(user.id),
        updated_value={"email": user.email, "role": user.role},
        ip_address=get_client_ip(request),
        details=f"Created user {user.email} with role {user.role}",
    )
    db.commit()
    db.refresh(user)
    return UserSummary.model_validate(user)


@router.patch("/{user_id}", response_model=UserSummary)
def update_user(
    user_id: int,
    payload: UserUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN.value)),
):
    enforce_non_demo_user(current_user, "modifying user roles or status")
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if target.is_demo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo user profiles cannot be altered")

    prev = {"role": target.role, "is_active": target.is_active}
    if payload.role is not None:
        target.role = payload.role
    if payload.is_active is not None:
        target.is_active = payload.is_active

    record_audit_log(
        db,
        user=current_user,
        action="USER_UPDATED",
        resource_type="user",
        resource_id=str(target.id),
        previous_value=prev,
        updated_value={"role": target.role, "is_active": target.is_active},
        ip_address=get_client_ip(request),
        details=f"Updated user {target.email}",
    )
    db.commit()
    db.refresh(target)
    return UserSummary.model_validate(target)
