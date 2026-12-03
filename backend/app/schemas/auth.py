from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class DemoLoginRequest(BaseModel):
    role: str = Field(pattern="^(analyst|auditor|admin)$")


class UserSummary(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool
    is_demo: bool
    theme_preference: str
    created_at: datetime
    last_login_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    demo_session_id: Optional[str] = None
    user: UserSummary


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(pattern="^(admin|analyst|auditor)$")


class UserUpdate(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(admin|analyst|auditor)$")
    is_active: Optional[bool] = None
    theme_preference: Optional[str] = Field(default=None, pattern="^(light|dark)$")
