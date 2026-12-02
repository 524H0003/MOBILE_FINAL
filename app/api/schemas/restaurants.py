"""Restaurant API schemas."""

from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import RestaurantStatus
from app.domain.types import AddressType, MoneyType, PhoneNumberType


class RestaurantBase(BaseModel):
    """Base restaurant schema."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    address: AddressType
    phone: PhoneNumberType
    email: str | None = Field(default=None, max_length=255)
    cuisine_type: str | None = Field(default=None, max_length=100)
    opening_time: time
    closing_time: time
    delivery_radius_km: Decimal = Field(..., ge=Decimal("0.1"), le=Decimal("100.0"))
    minimum_order_amount: MoneyType
    delivery_fee: MoneyType
    status: RestaurantStatus = RestaurantStatus.PENDING
    busy_until: datetime | None = None
    weekly_schedule: dict[str, dict[str, object]] = Field(default_factory=dict)
    custom_schedules: list[dict[str, object]] = Field(default_factory=list)
    avatar_url: str | None = None
    cover_url: str | None = None


class RestaurantCreate(RestaurantBase):
    """Restaurant creation schema."""

    model_config = ConfigDict(extra="forbid")


class RestaurantUpdate(BaseModel):
    """Restaurant update schema."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    address: AddressType | None = None
    phone: PhoneNumberType | None = None
    email: str | None = Field(default=None, max_length=255)
    cuisine_type: str | None = Field(default=None, max_length=100)
    opening_time: time | None = None
    closing_time: time | None = None
    delivery_radius_km: Decimal | None = Field(default=None, ge=Decimal("0.1"), le=Decimal("100.0"))
    minimum_order_amount: MoneyType | None = None
    delivery_fee: MoneyType | None = None
    status: RestaurantStatus | None = None
    busy_until: datetime | None = None
    weekly_schedule: dict[str, dict[str, object]] | None = None
    custom_schedules: list[dict[str, object]] | None = None
    avatar_url: str | None = None
    cover_url: str | None = None


class RestaurantBusyUpdate(BaseModel):
    """Set a temporary busy window for a restaurant."""

    model_config = ConfigDict(extra="forbid")

    duration_minutes: Literal[15, 30, 60, 1440] | None = None


class RestaurantResponse(RestaurantBase):
    """Restaurant response schema."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    owner_id: UUID
    rating: Decimal = Field(default=Decimal("0.0"), ge=0, le=5)
    total_reviews: int = Field(default=0, ge=0)
    created_at: datetime
    updated_at: datetime


class RestaurantSummaryResponse(BaseModel):
    """Restaurant summary response schema."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    name: str
    cuisine_type: str | None = None
    status: RestaurantStatus
    minimum_order_amount: MoneyType
    delivery_fee: MoneyType
    rating: Decimal = Field(default=Decimal("0.0"), ge=0, le=5)
    total_reviews: int = Field(default=0, ge=0)
    avatar_url: str | None = None
    cover_url: str | None = None
