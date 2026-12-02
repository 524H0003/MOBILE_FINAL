"""Order API schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.api.schemas.modifiers import ModifierResponse
from app.domain.enums import DeliveryProvider, OrderStatus, PaymentStatus
from app.domain.types import AddressType, MoneyDecimal, MoneyType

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



class OrderItemCreate(BaseModel):
    """Order item creation schema."""

    model_config = ConfigDict(extra="forbid")

    menu_item_id: UUID
    quantity: int = Field(..., ge=1, le=100)
    special_instructions: str | None = Field(default=None, max_length=500)
    modifier_ids: list[UUID] = Field(default_factory=list)


class OrderItemResponse(BaseModel):
    """Order item response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    menu_item_id: UUID
    menu_item_name: str
    unit_price: MoneyDecimal
    quantity: int
    subtotal: MoneyDecimal
    special_instructions: str | None = None
    modifiers: list[ModifierResponse] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return {
                "id": data.get("id"),
                "menu_item_id": data.get("menu_item_id"),
                "menu_item_name": data.get("menu_item_name"),
                "unit_price": data.get("unit_price", data.get("menu_item_price")),
                "quantity": data.get("quantity"),
                "subtotal": data.get("subtotal"),
                "special_instructions": data.get("special_instructions", data.get("note")),
                "modifiers": data.get("modifiers", []),
                "allergens": data.get("allergens", []),
            }
        return {
            "id": data.id,
            "menu_item_id": data.menu_item_id,
            "menu_item_name": data.menu_item_name,
            "unit_price": getattr(data.menu_item_price, "amount", data.menu_item_price),
            "quantity": data.quantity,
            "subtotal": data.subtotal,
            "special_instructions": data.note,
            "modifiers": data.modifiers,
            "allergens": data.allergens,
        }


class OrderCreate(BaseModel):
    """Order creation schema."""

    model_config = ConfigDict(extra="forbid")

    restaurant_id: UUID
    items: list[OrderItemCreate] = Field(..., min_length=1)
    delivery_address: AddressType
    promotion_code: str | None = Field(default=None, max_length=50)
    delivery_provider: DeliveryProvider = DeliveryProvider.AHAMOVE
    notes: str | None = Field(default=None, max_length=1000)
    scheduled_for: datetime | None = None


class OrderStatusUpdate(BaseModel):
    """Order status update schema."""

    model_config = ConfigDict(extra="forbid")

    status: OrderStatus
    reason: str | None = Field(default=None, max_length=500)


class OrderResponse(BaseModel):
    """Order response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    customer_id: UUID
    restaurant_id: UUID
    restaurant_name: str = ""
    status: OrderStatus
    payment_status: PaymentStatus = PaymentStatus.PENDING
    items: list[OrderItemResponse]
    subtotal: MoneyDecimal
    discount_amount: MoneyDecimal
    delivery_fee: MoneyDecimal
    total_amount: MoneyDecimal
    delivery_address: dict[str, Any]
    delivery_provider: DeliveryProvider = DeliveryProvider.AHAMOVE
    promotion_code: str | None = None
    notes: str | None = None
    scheduled_for: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return {
                "id": data.get("id"),
                "customer_id": data.get("customer_id"),
                "restaurant_id": data.get("restaurant_id"),
                "restaurant_name": data.get("restaurant_name", ""),
                "status": data.get("status"),
                "payment_status": data.get("payment_status", PaymentStatus.PENDING),
                "items": data.get("items", []),
                "subtotal": data.get("subtotal"),
                "discount_amount": data.get("discount_amount"),
                "delivery_fee": data.get("delivery_fee"),
                "total_amount": data.get("total_amount"),
                "delivery_address": data.get("delivery_address"),
                "delivery_provider": data.get("delivery_provider"),
                "promotion_code": data.get("promotion_code"),
                "notes": data.get("notes", data.get("customer_note")),
                "scheduled_for": data.get("scheduled_for"),
                "created_at": data.get("created_at"),
                "updated_at": data.get("updated_at"),
            }
        return {
            "id": data.id,
            "customer_id": data.customer_id,
            "restaurant_id": data.restaurant_id,
            "restaurant_name": getattr(data, "restaurant_name", ""),
            "status": data.status,
            "payment_status": getattr(data, "payment_status", PaymentStatus.PENDING),
            "items": data.items,
            "subtotal": data.subtotal,
            "discount_amount": data.discount_amount,
            "delivery_fee": data.delivery_fee,
            "total_amount": data.total_amount,
            "delivery_address": _address_dict(data.delivery_address),
            "delivery_provider": data.delivery_provider,
            "promotion_code": data.promotion_code,
            "notes": data.customer_note,
            "scheduled_for": getattr(data, "scheduled_for", None),
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }


class OrderSummaryResponse(BaseModel):
    """Order summary response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    restaurant_name: str = ""
    status: OrderStatus
    payment_status: PaymentStatus = PaymentStatus.PENDING
    total_amount: MoneyDecimal
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return data
        return {
            "id": data.id,
            "restaurant_name": getattr(data, "restaurant_name", ""),
            "status": data.status,
            "payment_status": getattr(data, "payment_status", PaymentStatus.PENDING),
            "total_amount": data.total_amount,
            "created_at": data.created_at,
        }
