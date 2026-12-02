"""Delivery API schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from app.domain.enums import DeliveryProvider, DeliveryStatus
from app.domain.types import AddressType, MoneyDecimal, MoneyType, PhoneNumberType, PhoneStr


class DeliveryQuoteRequest(BaseModel):
    """Request a distance-based shipping quote before payment."""

    model_config = ConfigDict(extra="forbid")

    pickup: AddressType
    dropoff: AddressType
    provider: DeliveryProvider = DeliveryProvider.AHAMOVE


class DeliveryQuoteResponse(BaseModel):
    """Shipping quote returned by AhaMove/Lalamove adapter."""

    model_config = ConfigDict(extra="forbid")

    provider: DeliveryProvider
    fee: MoneyType
    distance_km: MoneyDecimal
    estimated_duration_minutes: int


class DeliveryResponse(BaseModel):
    """Delivery response schema."""

    model_config = ConfigDict(extra="ignore", from_attributes=True)

    id: UUID
    order_id: UUID
    status: DeliveryStatus
    provider: DeliveryProvider | None = None
    provider_order_id: str | None = None
    driver_name: str | None = None
    driver_phone: PhoneStr | None = None
    driver_vehicle: str | None = None
    driver_license_plate: str | None = None
    driver_current_location: dict[str, Any] | None = None
    distance_km: MoneyDecimal | None = None
    estimated_duration_minutes: int | None = None
    tracking_url: str | None = None
    pickup_address: dict[str, Any]
    dropoff_address: dict[str, Any]
    fee: MoneyDecimal
    estimated_pickup_at: datetime | None = None
    estimated_dropoff_at: datetime | None = None
    picked_up_at: datetime | None = None
    delivered_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="before")
    @classmethod
    def _from_entity(cls, data: Any) -> Any:
        """Map domain entity field names onto the API schema."""
        if isinstance(data, dict):
            return data

        def _address(value: Any) -> Any:
            if value is None:
                return None
            if hasattr(value, "model_dump"):
                return value.model_dump()
            return value

        driver_phone = data.driver_phone
        if driver_phone is not None and not isinstance(driver_phone, str):
            driver_phone = getattr(driver_phone, "number", None) or str(driver_phone)

        return {
            "id": data.id,
            "order_id": data.order_id,
            "status": data.status,
            "provider": data.provider,
            "provider_order_id": data.provider_order_id,
            "driver_name": data.driver_name,
            "driver_phone": driver_phone,
            "driver_vehicle": data.driver_vehicle,
            "driver_license_plate": data.driver_license_plate,
            "driver_current_location": getattr(data, "driver_current_location", None),
            "distance_km": data.distance_km,
            "estimated_duration_minutes": data.estimated_duration_minutes,
            "tracking_url": data.tracking_url,
            "pickup_address": _address(data.pickup_address),
            "dropoff_address": _address(data.dropoff_address),
            "fee": data.fee.amount if hasattr(data.fee, "amount") else data.fee,
            "estimated_pickup_at": getattr(data, "estimated_pickup_at", None),
            "estimated_dropoff_at": getattr(data, "estimated_dropoff_at", None),
            "picked_up_at": data.picked_up_at,
            "delivered_at": data.delivered_at,
            "created_at": data.created_at,
            "updated_at": data.updated_at,
        }


class DeliveryDispatchRequest(BaseModel):
    """Manual delivery dispatch request (admin/restaurant)."""

    model_config = ConfigDict(extra="forbid")

    provider: DeliveryProvider


class DeliveryTrackingUpdate(BaseModel):
    """Delivery tracking update from provider webhook."""

    model_config = ConfigDict(extra="forbid")

    status: DeliveryStatus
    driver_name: str | None = None
    driver_phone: PhoneNumberType | None = None
    driver_vehicle: str | None = None
    driver_license_plate: str | None = None
    tracking_url: str | None = None
    estimated_pickup_at: datetime | None = None
    estimated_dropoff_at: datetime | None = None
    picked_up_at: datetime | None = None
    delivered_at: datetime | None = None
