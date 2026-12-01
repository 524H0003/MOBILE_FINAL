"""Unified domain types with Pydantic Annotated and SQLAlchemy TypeDecorators.

This module provides the single source of truth for value object definitions,
combining Pydantic validation/serialization with SQLAlchemy persistence.
"""

from __future__ import annotations

import json
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from pydantic import BeforeValidator, PlainSerializer, WithJsonSchema
from pydantic_core import core_schema
from sqlalchemy import String, Numeric, Text, TypeDecorator
from sqlalchemy.dialects.postgresql import JSONB
from typing_extensions import Annotated

from app.domain.value_objects import Address, Coordinates, Money, PhoneNumber


# =============================================================================
# Pydantic Annotated Types (for API schemas and domain entities)
# =============================================================================

def _validate_phone(value: str | PhoneNumber) -> PhoneNumber:
    """Parse and validate phone number from string or PhoneNumber."""
    if isinstance(value, PhoneNumber):
        return value
    return PhoneNumber(number=PhoneNumber.normalize(value))


def _serialize_phone(value: PhoneNumber) -> str:
    """Serialize PhoneNumber to string for JSON/API."""
    return value.number


PhoneNumberType = Annotated[
    PhoneNumber,
    BeforeValidator(_validate_phone),
    PlainSerializer(_serialize_phone, return_type=str, when_used="json"),
    WithJsonSchema({"type": "string", "pattern": r"^\+84[35789]\d{8}$"}),
]


def _validate_money(value: Decimal | float | int | str | Money) -> Money:
    """Parse and validate money from various input types."""
    if isinstance(value, Money):
        return value
    if isinstance(value, (int, float)):
        value = Decimal(str(value))
    elif isinstance(value, str):
        value = Decimal(value)
    return Money(amount=value)


def _serialize_money(value: Money) -> Decimal:
    """Serialize Money to Decimal for JSON/API."""
    return value.amount


MoneyType = Annotated[
    Money,
    BeforeValidator(_validate_money),
    PlainSerializer(_serialize_money, return_type=Decimal, when_used="json"),
    WithJsonSchema({"type": "number", "format": "decimal"}),
]


def _validate_positive_money(value: Decimal | float | int | str | Money) -> Money:
    """Parse money and require a strictly positive amount."""
    money = _validate_money(value)
    if money.amount <= 0:
        raise ValueError("Amount must be greater than 0")
    return money


PositiveMoneyType = Annotated[
    Money,
    BeforeValidator(_validate_positive_money),
    PlainSerializer(_serialize_money, return_type=Decimal, when_used="json"),
    WithJsonSchema({"type": "number", "format": "decimal", "exclusiveMinimum": 0}),
]


def _validate_address(value: dict | Address) -> Address:
    """Parse and validate address from dict or Address."""
    if isinstance(value, Address):
        return value
    if isinstance(value, dict):
        return Address(
            address=value.get("address", ""),
            latitude=value.get("latitude"),
            longitude=value.get("longitude"),
        )
    raise ValueError(f"Cannot parse address from {type(value)}")


def _serialize_address(value: Address) -> dict:
    """Serialize Address to dict for JSON/API."""
    return {
        "address": value.address,
        "latitude": value.latitude,
        "longitude": value.longitude,
    }


AddressType = Annotated[
    Address,
    BeforeValidator(_validate_address),
    PlainSerializer(_serialize_address, return_type=dict, when_used="json"),
    WithJsonSchema({
        "type": "object",
        "properties": {
            "address": {"type": "string"},
            "latitude": {"type": "number", "format": "float"},
            "longitude": {"type": "number", "format": "float"},
        },
    }),
]


def _validate_coordinates(value: dict | Coordinates) -> Coordinates:
    """Parse and validate coordinates from dict or Coordinates."""
    if isinstance(value, Coordinates):
        return value
    if isinstance(value, dict):
        return Coordinates(
            latitude=value["latitude"],
            longitude=value["longitude"],
        )
    raise ValueError(f"Cannot parse coordinates from {type(value)}")


def _serialize_coordinates(value: Coordinates) -> dict:
    """Serialize Coordinates to dict for JSON/API."""
    return {
        "latitude": value.latitude,
        "longitude": value.longitude,
    }


CoordinatesType = Annotated[
    Coordinates,
    BeforeValidator(_validate_coordinates),
    PlainSerializer(_serialize_coordinates, return_type=dict, when_used="json"),
    WithJsonSchema({
        "type": "object",
        "properties": {
            "latitude": {"type": "number", "format": "float", "minimum": -90, "maximum": 90},
            "longitude": {"type": "number", "format": "float", "minimum": -180, "maximum": 180},
        },
        "required": ["latitude", "longitude"],
    }),
]


# =============================================================================
# SQLAlchemy TypeDecorators (for ORM persistence)
# =============================================================================

class PhoneNumberTypeDecorator(TypeDecorator):
    """SQLAlchemy TypeDecorator for PhoneNumber value object."""
    
    impl = String(20)
    cache_ok = True

    def process_bind_param(self, value: PhoneNumber | None, dialect) -> str | None:
        """Convert PhoneNumber to string for database storage."""
        if value is None:
            return None
        if isinstance(value, PhoneNumber):
            return value.number
        return PhoneNumber.normalize(str(value))

    def process_result_value(self, value: str | None, dialect) -> PhoneNumber | None:
        """Convert string from database to PhoneNumber."""
        if value is None:
            return None
        return PhoneNumber(number=value)


class MoneyTypeDecorator(TypeDecorator):
    """SQLAlchemy TypeDecorator for Money value object."""
    
    impl = Numeric(12, 2)
    cache_ok = True

    def process_bind_param(self, value: Money | None, dialect) -> Decimal | None:
        """Convert Money to Decimal for database storage."""
        if value is None:
            return None
        if isinstance(value, Money):
            return value.amount
        return Decimal(str(value))

    def process_result_value(self, value: Decimal | None, dialect) -> Money | None:
        """Convert Decimal from database to Money."""
        if value is None:
            return None
        return Money(amount=value)


class AddressTypeDecorator(TypeDecorator):
    """SQLAlchemy TypeDecorator for Address value object (stored as JSON)."""
    
    impl = JSONB
    cache_ok = True

    def process_bind_param(self, value: Address | None, dialect) -> dict | None:
        """Convert Address to dict for database storage."""
        if value is None:
            return None
        if isinstance(value, Address):
            return {
                "address": value.address,
                "latitude": value.latitude,
                "longitude": value.longitude,
            }
        return value

    def process_result_value(self, value: dict | None, dialect) -> Address | None:
        """Convert dict from database to Address."""
        if value is None:
            return None
        return Address(
            address=value.get("address", ""),
            latitude=value.get("latitude"),
            longitude=value.get("longitude"),
        )


class CoordinatesTypeDecorator(TypeDecorator):
    """SQLAlchemy TypeDecorator for Coordinates value object (stored as JSON)."""
    
    impl = JSONB
    cache_ok = True

    def process_bind_param(self, value: Coordinates | None, dialect) -> dict | None:
        """Convert Coordinates to dict for database storage."""
        if value is None:
            return None
        if isinstance(value, Coordinates):
            return {
                "latitude": value.latitude,
                "longitude": value.longitude,
            }
        return value

    def process_result_value(self, value: dict | None, dialect) -> Coordinates | None:
        """Convert dict from database to Coordinates."""
        if value is None:
            return None
        return Coordinates(
            latitude=value["latitude"],
            longitude=value["longitude"],
        )


# =============================================================================
# Export all types for easy importing
# =============================================================================

__all__ = [
    # Pydantic Annotated types
    "PhoneNumberType",
    "MoneyType",
    "AddressType",
    "CoordinatesType",
    # SQLAlchemy TypeDecorators
    "PhoneNumberTypeDecorator",
    "MoneyTypeDecorator",
    "AddressTypeDecorator",
    "CoordinatesTypeDecorator",
]