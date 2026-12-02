"""Unified domain types with Pydantic Annotated and SQLAlchemy TypeDecorators.

This module provides the single source of truth for value object definitions,
combining Pydantic validation/serialization with SQLAlchemy persistence.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Any

from pydantic import BeforeValidator, PlainSerializer, WithJsonSchema
from sqlalchemy import JSON, Numeric, String, TypeDecorator

from app.domain.value_objects import Address, Money, PhoneNumber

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
    PlainSerializer(_serialize_phone, return_type=str, when_used="always"),
    WithJsonSchema({"type": "string", "pattern": r"^\+84[35789]\d{8}$"}),
]


def _coerce_phone_str(value: object) -> object:
    """Accept a PhoneNumber value object where a plain string is expected."""
    if isinstance(value, PhoneNumber):
        return value.number
    return value


PhoneStr = Annotated[str, BeforeValidator(_coerce_phone_str)]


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
    PlainSerializer(_serialize_money, return_type=Decimal, when_used="always"),
    WithJsonSchema({"type": "number", "format": "decimal"}),
]


def _coerce_money_decimal(value: object) -> object:
    """Accept a Money value object (or its dump) where a plain Decimal is expected."""
    if isinstance(value, Money):
        return value.amount
    if isinstance(value, dict) and "amount" in value:
        return value["amount"]
    return value


MoneyDecimal = Annotated[Decimal, BeforeValidator(_coerce_money_decimal)]


def _validate_positive_money(value: Decimal | float | int | str | Money) -> Money:
    """Parse money and require a strictly positive amount."""
    money = _validate_money(value)
    if money.amount <= 0:
        raise ValueError("Amount must be greater than 0")
    return money


PositiveMoneyType = Annotated[
    Money,
    BeforeValidator(_validate_positive_money),
    PlainSerializer(_serialize_money, return_type=Decimal, when_used="always"),
    WithJsonSchema({"type": "number", "format": "decimal", "exclusiveMinimum": 0}),
]


def _validate_address(value: dict[str, Any] | Address | str) -> Address:
    """Parse and validate address from dict, string, or Address."""
    if isinstance(value, Address):
        return value
    if isinstance(value, str):
        return Address(address=value)
    if isinstance(value, dict):
        return Address(
            address=str(value.get("address") or ""),
            latitude=_as_float(value.get("latitude")),
            longitude=_as_float(value.get("longitude")),
        )
    raise ValueError(f"Cannot parse address from {type(value)}")


def _as_float(value: object) -> float | None:
    """Coerce an arbitrary value to float (or None)."""
    if value is None:
        return None
    if isinstance(value, (int, float, str, Decimal)):
        return float(value)
    raise ValueError(f"Cannot parse float from {type(value)}")


def _serialize_address(value: Address) -> dict[str, Any]:
    """Serialize Address to dict for JSON/API."""
    return {
        "address": value.address,
        "latitude": value.latitude,
        "longitude": value.longitude,
    }


AddressType = Annotated[
    Address,
    BeforeValidator(_validate_address),
    PlainSerializer(_serialize_address, return_type=dict[str, Any], when_used="always"),
    WithJsonSchema(
        {
            "type": "object",
            "properties": {
                "address": {"type": "string"},
                "latitude": {"type": "number", "format": "float"},
                "longitude": {"type": "number", "format": "float"},
            },
        }
    ),
]


# =============================================================================
# SQLAlchemy TypeDecorators (for ORM persistence)
# =============================================================================


class PhoneNumberTypeDecorator(TypeDecorator[PhoneNumber]):
    """SQLAlchemy TypeDecorator for PhoneNumber value object."""

    impl = String(20)
    cache_ok = True

    def process_bind_param(self, value: PhoneNumber | None, dialect: Any) -> str | None:
        """Convert PhoneNumber to string for database storage."""
        if value is None:
            return None
        if isinstance(value, PhoneNumber):
            return value.number
        return PhoneNumber.normalize(str(value))

    def process_result_value(self, value: str | None, dialect: Any) -> PhoneNumber | None:
        """Convert string from database to PhoneNumber."""
        if value is None:
            return None
        return PhoneNumber(number=value)


class MoneyTypeDecorator(TypeDecorator[Money]):
    """SQLAlchemy TypeDecorator for Money value object."""

    impl = Numeric(12, 2)
    cache_ok = True

    def process_bind_param(self, value: Money | None, dialect: Any) -> Decimal | None:
        """Convert Money to Decimal for database storage."""
        if value is None:
            return None
        if isinstance(value, Money):
            return value.amount
        return Decimal(str(value))

    def process_result_value(self, value: Decimal | None, dialect: Any) -> Money | None:
        """Convert Decimal from database to Money."""
        if value is None:
            return None
        return Money(amount=value)


class AddressTypeDecorator(TypeDecorator[Address]):
    """SQLAlchemy TypeDecorator for Address value object (stored as JSON)."""

    impl = JSON
    cache_ok = True

    def process_bind_param(self, value: Address | None, dialect: Any) -> dict[str, Any] | None:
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

    def process_result_value(self, value: dict[str, Any] | None, dialect: Any) -> Address | None:
        """Convert dict from database to Address."""
        if value is None:
            return None
        return Address(
            address=value.get("address", ""),
            latitude=_as_float(value.get("latitude")),
            longitude=_as_float(value.get("longitude")),
        )


# =============================================================================
# Export all types for easy importing
# =============================================================================

__all__ = [
    "AddressType",
    "AddressTypeDecorator",
    "MoneyType",
    "MoneyTypeDecorator",
    "PhoneNumberType",
    "PhoneNumberTypeDecorator",
]
