"""Order API schemas."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas.modifiers import ModifierResponse
from app.domain.enums import DeliveryProvider, OrderStatus, PaymentStatus
from app.domain.types import AddressType, MoneyType


class OrderItemCreate(BaseModel):
    """Order item creation schema."""

    model_config = ConfigDict(extra="forbid")

    menu_item_id: UUID
    quantity: int = Field(..., ge=1, le=100)
    special_instructions: str | None = Field(default=None, max_length=500)
    modifier_ids: list[UUID] = Field(default_factory=list)


class OrderItemResponse(BaseModel):
    """Order item response schema."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    menu_item_id: UUID
    menu_item_name: str
    unit_price: MoneyType
    quantity: int
    subtotal: MoneyType
    special_instructions: str | None = None
    modifiers: list[ModifierResponse] = Field(default_factory=list)
    allergens: list[str] = Field(default_factory=list)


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

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    customer_id: UUID
    restaurant_id: UUID
    restaurant_name: str
    status: OrderStatus
    payment_status: PaymentStatus
    items: list[OrderItemResponse]
    subtotal: MoneyType
    discount_amount: MoneyType
    delivery_fee: MoneyType
    total_amount: MoneyType
    delivery_address: AddressType
    delivery_provider: DeliveryProvider = DeliveryProvider.AHAMOVE
    promotion_code: str | None = None
    notes: str | None = None
    scheduled_for: datetime | None = None
    created_at: datetime
    updated_at: datetime


class OrderSummaryResponse(BaseModel):
    """Order summary response schema."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    restaurant_name: str
    status: OrderStatus
    payment_status: PaymentStatus
    total_amount: MoneyType
    created_at: datetime
