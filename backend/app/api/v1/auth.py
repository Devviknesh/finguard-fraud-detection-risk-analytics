from datetime import datetime, timezone
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import COOKIE_NAME, _extract_token, get_client_ip, get_current_user
from app.core.security import create_access_token, decode_access_token, rate_limiter, verify_password
from app.models.user import User
from app.schemas.auth import DemoLoginRequest, LoginRequest, TokenResponse, UserSummary, UserUpdate
from app.services.audit_service import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])
DEMO_SID_COOKIE = "finguard_demo_sid"
_VALID_SID_RE = re.compile(r"^[a-fA-F0-9]{16,48}$")


def _resolve_demo_sid(request: Request, is_demo: bool) -> str | None:
    if not is_demo:
        return None
    header_sid = request.headers.get("X-Demo-Session", "").strip()
    if _VALID_SID_RE.match(header_sid):
        return header_sid
    cookie_sid = request.cookies.get(DEMO_SID_COOKIE, "").strip()
    if _VALID_SID_RE.match(cookie_sid):
        return cookie_sid
    return secrets.token_hex(12)


def _issue_session_response(
    user: User, request: Request, response: Response, db: Session, ip: str, action: str
) -> TokenResponse:
    settings = get_settings()
    demo_sid = _resolve_demo_sid(request, user.is_demo)
    token = create_access_token(str(user.id), user.role, user.is_demo, demo_session_id=demo_sid)
    user.last_login_at = datetime.now(timezone.utc)

    record_audit_log(
        db,
        user=user,
        action=action,
        resource_type="auth_session",
        resource_id=str(user.id),
        ip_address=ip,
        details=f"Authenticated as {user.role} (demo={user.is_demo})",
        demo_session_id=demo_sid,
    )
    db.commit()
    db.refresh(user)

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    if demo_sid:
        response.set_cookie(
            key=DEMO_SID_COOKIE,
            value=demo_sid,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            max_age=60 * 60 * 24,
            path="/",
        )

    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
        demo_session_id=demo_sid,
        user=UserSummary.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    ip = get_client_ip(request)
    if not rate_limiter.check(f"login:{ip}:{payload.email.lower()}", max_requests=10, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait one minute before trying again.",
        )

    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            user_email=payload.email.lower(),
            action="AUTH_LOGIN_FAILED",
            resource_type="auth_session",
            ip_address=ip,
            details="Invalid email or password",
            commit=True,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    return _issue_session_response(user, request, response, db, ip, "AUTH_LOGIN_SUCCESS")


@router.post("/demo-login", response_model=TokenResponse)
def demo_login(
    payload: DemoLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.ALLOW_PUBLIC_DEMO_LOGIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Public demo login is disabled")

    ip = get_client_ip(request)
    if not rate_limiter.check(f"demo-login:{ip}", max_requests=20, window_seconds=60):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Demo login rate limit exceeded")

    email_map = {
        "analyst": "analyst.demo@finguard.in",
        "auditor": "auditor.demo@finguard.in",
        "admin": "admin.demo@finguard.in",
    }
    target_email = email_map[payload.role]
    user = db.query(User).filter(User.email == target_email, User.is_demo.is_(True)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demo user profile is unavailable")

    return _issue_session_response(user, request, response, db, ip, "AUTH_DEMO_LOGIN")


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ip = get_client_ip(request)
    demo_sid = getattr(request.state, "demo_session_id", None)
    record_audit_log(
        db,
        user=current_user,
        action="AUTH_LOGOUT",
        resource_type="auth_session",
        resource_id=str(current_user.id),
        ip_address=ip,
        details="User logged out",
        demo_session_id=demo_sid,
        commit=True,
    )
    response.delete_cookie(key=COOKIE_NAME, path="/")
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user)):
    return UserSummary.model_validate(current_user)


@router.get("/session")
def get_session(request: Request, db: Session = Depends(get_db)):
    token = _extract_token(request)
    if not token:
        return {"authenticated": False, "user": None}
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except Exception:
        return {"authenticated": False, "user": None}
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        return {"authenticated": False, "user": None}
    return {"authenticated": True, "user": UserSummary.model_validate(user)}


@router.patch("/me/preferences", response_model=UserSummary)
def update_preferences(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if payload.theme_preference is not None:
        current_user.theme_preference = payload.theme_preference
        db.commit()
        db.refresh(current_user)
    return UserSummary.model_validate(current_user)
