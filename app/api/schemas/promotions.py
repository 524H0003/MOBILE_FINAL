"""Promotion API schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.domain.enums import DiscountType, PromotionStatus
from app.domain.types import MoneyDecimal, MoneyType
from app.domain.value_objects import Money


def _zero_money() -> Money:
    """Default zero money amount."""
    return Money(amount=Decimal("0"))


class PromotionBase(BaseModel):
    """Base promotion schema."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=1, max_length=50)
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    discount_type: DiscountType
    discount_value: MoneyDecimal = Field(..., ge=Decimal("0"))
    minimum_order_amount: MoneyType = Field(default_factory=_zero_money)
    maximum_discount_amount: MoneyType | None = None
    start_date: date
    end_date: date
    usage_limit: int | None = Field(default=None, ge=1)
    user_usage_limit: int = Field(default=1, ge=1)
    status: PromotionStatus = PromotionStatus.ACTIVE
    applicable_item_ids: list[UUID] = Field(default_factory=list)
    applicable_category_ids: list[UUID] = Field(default_factory=list)


class PromotionCreate(PromotionBase):
    """Promotion creation schema."""

    model_config = ConfigDict(extra="forbid")


class PromotionUpdate(BaseModel):
    """Promotion update schema."""

    model_config = ConfigDict(extra="forbid")

    code: str | None = Field(default=None, min_length=1, max_length=50)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    discount_type: DiscountType | None = None
    discount_value: MoneyDecimal | None = Field(default=None, ge=Decimal("0"))
    minimum_order_amount: MoneyType | None = None
    maximum_discount_amount: MoneyType | None = None
    start_date: date | None = None
    end_date: date | None = None
    usage_limit: int | None = Field(default=None, ge=1)
    user_usage_limit: int | None = Field(default=None, ge=1)
    status: PromotionStatus | None = None
    applicable_item_ids: list[UUID] | None = None
    applicable_category_ids: list[UUID] | None = None


class PromotionResponse(BaseModel):
    """Promotion response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    restaurant_id: UUID
    code: str
    title: str
    description: str | None = None
    discount_type: DiscountType
    discount_value: MoneyDecimal
    minimum_order_amount: MoneyDecimal = Decimal("0")
    maximum_discount_amount: MoneyDecimal | None = None
    start_date: date
    end_date: date
    usage_limit: int | None = None
    user_usage_limit: int = 1
    status: PromotionStatus = PromotionStatus.ACTIVE
    applicable_item_ids: list[UUID] = Field(default_factory=list)
    applicable_category_ids: list[UUID] = Field(default_factory=list)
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
            "restaurant_id": data.restaurant_id,
            "code": data.name,
            "title": data.name,
            "description": data.description,
            "discount_type": data.type,
            "discount_value": data.value,
            "minimum_order_amount": data.min_order_amount,
            "maximum_discount_amount": data.max_discount_amount,
            "start_date": data.start_at.date(),
            "end_date": data.end_at.date(),
            "usage_limit": data.usage_limit,
            "user_usage_limit": data.user_usage_limit,
            "status": getattr(data, "status", None) or (
                PromotionStatus.ACTIVE if data.is_active else PromotionStatus.INACTIVE
            ),
            "applicable_item_ids": data.applicable_menu_item_ids,
            "applicable_category_ids": data.applicable_category_ids,
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }
