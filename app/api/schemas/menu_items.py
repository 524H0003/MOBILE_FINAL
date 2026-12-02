"""Menu item API schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.api.schemas.modifiers import ModifierGroupCreate, ModifierGroupResponse
from app.domain.enums import MenuItemStatus
from app.domain.types import MoneyDecimal, MoneyType, PositiveMoneyType


class MenuItemBase(BaseModel):
    """Base menu item schema."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    price: PositiveMoneyType
    discounted_price: MoneyType | None = None
    image_url: str | None = None
    status: MenuItemStatus = MenuItemStatus.AVAILABLE
    is_featured: bool = False
    preparation_time_minutes: int = Field(default=15, ge=0)
    allergens: list[str] = Field(default_factory=list)


class MenuItemCreate(MenuItemBase):
    """Menu item creation schema."""

    model_config = ConfigDict(extra="forbid")

    category_id: UUID
    modifier_groups: list[ModifierGroupCreate] = Field(default_factory=list)


class MenuItemUpdate(BaseModel):
    """Menu item update schema."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    price: PositiveMoneyType | None = None
    discounted_price: MoneyType | None = None
    image_url: str | None = None
    category_id: UUID | None = None
    status: MenuItemStatus | None = None
    is_featured: bool | None = None
    preparation_time_minutes: int | None = Field(default=None, ge=0)
    allergens: list[str] | None = None
    modifier_groups: list[ModifierGroupCreate] | None = None


class MenuItemResponse(BaseModel):
    """Menu item response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    restaurant_id: UUID
    category_id: UUID
    name: str
    description: str | None = None
    price: MoneyDecimal
    discounted_price: MoneyDecimal | None = None
    image_url: str | None = None
    status: MenuItemStatus
    is_featured: bool = False
    preparation_time_minutes: int = 15
    allergens: list[str] = Field(default_factory=list)
    modifier_groups: list[ModifierGroupResponse] = Field(default_factory=list)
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
            "category_id": data.category_id,
            "name": data.name,
            "description": data.description,
            "price": data.price,
            "discounted_price": data.original_price,
            "image_url": data.image_url,
            "status": data.status,
            "is_featured": getattr(data, "is_featured", False),
            "preparation_time_minutes": data.preparation_time_minutes,
            "allergens": data.allergens,
            "modifier_groups": data.modifier_groups,
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }


class MenuItemSummaryResponse(BaseModel):
    """Menu item summary response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    name: str
    price: MoneyDecimal
    discounted_price: MoneyDecimal | None = None
    image_url: str | None = None
    status: MenuItemStatus
    preparation_time_minutes: int

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return data
        return {
            "id": data.id,
            "name": data.name,
            "price": data.price,
            "discounted_price": data.original_price,
            "image_url": data.image_url,
            "status": data.status,
            "preparation_time_minutes": data.preparation_time_minutes,
        }
