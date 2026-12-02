"""Shared mapping helpers between ORM and domain."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from app.domain.value_objects import Address, Money, PhoneNumber


def money(amount: Decimal | Money | None) -> Money | None:
    """Build Money from Decimal, or None.

    ``MoneyTypeDecorator.process_result_value`` hands back a ``Money`` instance,
    while most call sites still pass a plain ``Decimal``. Accept both.
    """
    if amount is None:
        return None
    if isinstance(amount, Money):
        return amount
    return Money(amount=amount)


def money_required(amount: Decimal | Money) -> Money:
    """Build required Money from Decimal.

    Accepts an already-built ``Money`` (as returned by ``MoneyTypeDecorator``).
    """
    if isinstance(amount, Money):
        return amount
    return Money(amount=amount)


def phone(number: str | PhoneNumber) -> PhoneNumber:
    """Build PhoneNumber from a raw string or an already-built value object.

    ``PhoneNumberTypeDecorator.process_result_value`` hands back a ``PhoneNumber``
    instance, while most call sites still pass a plain string. Accept both.
    """
    if isinstance(number, PhoneNumber):
        return number
    return PhoneNumber.parse(number)


def phone_optional(number: str | PhoneNumber | None) -> PhoneNumber | None:
    """Build optional PhoneNumber."""
    if number is None:
        return None
    return phone(number)


def address(
    *,
    address: str,
    latitude: float | None = None,
    longitude: float | None = None,
) -> Address:
    """Build Address value object."""
    return Address(
        address=address,
        latitude=latitude,
        longitude=longitude,
    )


def split_csv(value: str | None) -> list[str]:
    """Parse comma-separated string list."""
    if not value:
        return []
    return [part for part in value.split(",") if part.strip()]


def join_csv(values: list[str]) -> str | None:
    """Serialize string list to CSV."""
    if not values:
        return None
    return ",".join(values)


def dumps_json(data: dict[str, Any] | None) -> str | None:
    """Serialize a dict (flat or nested, e.g. a schedule) to a JSON string."""
    if not data:
        return None
    return json.dumps(data)


def loads_json(value: str | None) -> dict[str, Any]:
    """Deserialize a JSON object string into ``dict[str, Any]``.

    Used for both schedules (nested ``dict[str, dict[str, object]]``) and the
    ``custom_schedules`` envelope (``{"items": [...]}``), so the value type is
    intentionally left open and narrowed by the caller.
    """
    if not value:
        return {}
    loaded = json.loads(value)
    if isinstance(loaded, dict):
        return loaded
    return {}
