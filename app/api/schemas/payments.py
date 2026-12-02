"""Payment API schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from app.domain.enums import PaymentMethod, PaymentStatus
from app.domain.types import MoneyDecimal, MoneyType


class PaymentCreate(BaseModel):
    """Payment creation schema."""

    model_config = ConfigDict(extra="forbid")

    order_id: UUID
    method: PaymentMethod


class PaymentMethodSelection(BaseModel):
    """Payment method selection for an existing order."""

    model_config = ConfigDict(extra="forbid")

    method: PaymentMethod


class PaymentResponse(BaseModel):
    """Payment response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    order_id: UUID
    method: PaymentMethod
    amount: MoneyDecimal
    status: PaymentStatus
    transaction_id: str | None = None
    paid_at: datetime | None = None
    provider_response: dict[str, object] | None = None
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
            "order_id": data.order_id,
            "method": data.provider,
            "amount": data.amount,
            "status": data.status,
            "transaction_id": data.provider_transaction_id,
            "paid_at": data.paid_at,
            "provider_response": data.provider_response,
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }


class PaymentIntentResponse(BaseModel):
    """Payment intent response (for gateway integration)."""

    model_config = ConfigDict(extra="forbid")

    payment_id: UUID
    order_id: UUID
    amount: MoneyDecimal
    method: PaymentMethod
    client_secret: str | None = None
    redirect_url: str | None = None
    expires_at: datetime | None = None
