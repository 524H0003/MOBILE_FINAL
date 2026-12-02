"""Restaurant API schemas."""

from __future__ import annotations

from datetime import datetime, time
from decimal import Decimal
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import RestaurantStatus
from app.domain.types import AddressType, MoneyDecimal, MoneyType, PhoneNumberType, PhoneStr


def _address_dict(value: object) -> object:
    """Convert an Address value object into a plain dict."""
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "address"):
        return {
            "address": getattr(value, "address", ""),
            "latitude": getattr(value, "latitude", None),
            "longitude": getattr(value, "longitude", None),
        }
    return value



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
    delivery_radius_km: MoneyDecimal = Field(..., ge=Decimal("0.1"), le=Decimal("100.0"))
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
    delivery_radius_km: MoneyDecimal | None = Field(default=None, ge=Decimal("0.1"), le=Decimal("100.0"))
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


class RestaurantResponse(BaseModel):
    """Restaurant response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    owner_id: UUID
    name: str
    description: str | None = None
    address: dict[str, Any]
    phone: PhoneStr
    email: str | None = None
    cuisine_type: str | None = None
    opening_time: time
    closing_time: time
    delivery_radius_km: MoneyDecimal
    minimum_order_amount: MoneyDecimal
    delivery_fee: MoneyDecimal
    status: RestaurantStatus
    busy_until: datetime | None = None
    weekly_schedule: dict[str, dict[str, object]] = Field(default_factory=dict)
    custom_schedules: list[dict[str, object]] = Field(default_factory=list)
    avatar_url: str | None = None
    cover_url: str | None = None
    rating: MoneyDecimal = Field(default=Decimal("0.0"), ge=0, le=5)
    total_reviews: int = Field(default=0, ge=0)
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return data
        return {
            "id": data.id,
            "owner_id": data.owner_id,
            "name": data.name,
            "description": data.description,
            "address": _address_dict(data.address),
            "phone": data.phone,
            "email": data.email,
            "cuisine_type": getattr(data, "cuisine_type", None),
            "opening_time": data.opening_time,
            "closing_time": data.closing_time,
            "delivery_radius_km": data.delivery_radius_km,
            "minimum_order_amount": data.min_order_amount,
            "delivery_fee": data.delivery_fee,
            "status": data.status if data.is_active else RestaurantStatus.SUSPENDED,
            "busy_until": data.busy_until,
            "weekly_schedule": data.weekly_schedule,
            "custom_schedules": data.custom_schedules,
            "avatar_url": data.logo_url,
            "cover_url": data.cover_image_url,
            "rating": data.rating,
            "total_reviews": data.total_reviews,
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }


class RestaurantSummaryResponse(BaseModel):
    """Restaurant summary response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    name: str
    cuisine_type: str | None = None
    status: RestaurantStatus
    minimum_order_amount: MoneyDecimal
    delivery_fee: MoneyDecimal
    rating: MoneyDecimal = Field(default=Decimal("0.0"), ge=0, le=5)
    total_reviews: int = Field(default=0, ge=0)
    avatar_url: str | None = None
    cover_url: str | None = None

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return data
        return {
            "id": data.id,
            "name": data.name,
            "cuisine_type": getattr(data, "cuisine_type", None),
            "status": data.status if data.is_active else RestaurantStatus.SUSPENDED,
            "minimum_order_amount": data.min_order_amount,
            "delivery_fee": data.delivery_fee,
            "rating": data.rating,
            "total_reviews": data.total_reviews,
            "avatar_url": data.logo_url,
            "cover_url": data.cover_image_url,
        }
