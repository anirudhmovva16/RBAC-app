"""Pydantic request/response schemas with input validation."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import Role, Status


# --- Auth ---
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


# --- User ---
class UserBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)
    role: Role = Role.USER
    manager_id: Optional[int] = None


class UserUpdate(BaseModel):
    """Admin/Super Admin update. All fields optional."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None
    status: Optional[Status] = None
    role: Optional[Role] = None
    manager_id: Optional[int] = None


class SelfUpdate(BaseModel):
    """A user editing their own profile (name/email only)."""
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    email: Optional[EmailStr] = None


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: Role
    status: Status
    is_deleted: bool
    manager_id: Optional[int]
    created_at: datetime
    last_login: Optional[datetime]


class UserListResponse(BaseModel):
    items: list[UserOut]
    total: int
    page: int
    page_size: int


# --- Audit logs ---
class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: Optional[int]
    actor_email: Optional[str]
    action: str
    target_id: Optional[int]
    target_email: Optional[str]
    details: Optional[str]
    timestamp: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogOut]
    total: int
    page: int
    page_size: int


# --- Settings ---
class SettingOut(BaseModel):
    key: str
    value: str


class SettingUpdate(BaseModel):
    value: str = Field(max_length=255)
