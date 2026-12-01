"""Delivery API schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import DeliveryProvider, DeliveryStatus
from app.domain.types import AddressType, CoordinatesType, MoneyType, PhoneNumberType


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
    distance_km: Decimal
    estimated_duration_minutes: int


class DeliveryResponse(BaseModel):
    """Delivery response schema."""

    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    order_id: UUID
    status: DeliveryStatus
    provider: DeliveryProvider | None = None
    provider_order_id: str | None = None
    driver_name: str | None = None
    driver_phone: PhoneNumberType | None = None
    driver_vehicle: str | None = None
    driver_license_plate: str | None = None
    driver_current_location: CoordinatesType | None = None
    distance_km: Decimal | None = None
    estimated_duration_minutes: int | None = None
    tracking_url: str | None = None
    pickup_address: AddressType
    dropoff_address: AddressType
    fee: MoneyType
    estimated_pickup_at: datetime | None = None
    estimated_dropoff_at: datetime | None = None
    picked_up_at: datetime | None = None
    delivered_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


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
