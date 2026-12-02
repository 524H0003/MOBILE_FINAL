"""User API schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.domain.enums import UserRole
from app.domain.types import PhoneNumberType, PhoneStr


class UserBase(BaseModel):
    """Base user schema."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    phone: PhoneNumberType
    full_name: str = Field(..., min_length=1, max_length=255)
    role: UserRole
    is_active: bool = True


class UserCreate(UserBase):
    """User creation schema (admin only)."""

    model_config = ConfigDict(extra="forbid")

    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
    """User update schema."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr | None = None
    phone: PhoneNumberType | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    role: UserRole | None = None
    is_active: bool | None = None


class UserResponse(BaseModel):
    """User response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    email: EmailStr
    phone: PhoneStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserProfileResponse(BaseModel):
    """Current user profile response."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    email: EmailStr
    phone: PhoneStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime
