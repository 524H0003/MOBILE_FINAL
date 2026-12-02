"""Shared mapping helpers between ORM and domain."""

from __future__ import annotations

import json
import uuid
from decimal import Decimal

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
    return PhoneNumber(number=PhoneNumber.normalize(number))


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


def split_csv_uuids(value: str | None) -> list[uuid.UUID]:
    """Parse comma-separated UUID string."""
    if not value:
        return []
    return [uuid.UUID(part) for part in value.split(",") if part.strip()]


def join_csv_uuids(values: list[uuid.UUID]) -> str | None:
    """Serialize UUID list to CSV string."""
    if not values:
        return None
    return ",".join(str(v) for v in values)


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


def dumps_json(data: dict[str, object] | None) -> str | None:
    """Serialize dict to JSON string."""
    if not data:
        return None
    return json.dumps(data)


def dumps_json_schedule(data: dict[str, dict[str, object]] | None) -> str | None:
    """Serialize schedule dict to JSON string."""
    if not data:
        return None
    return json.dumps(data)


def loads_json(value: str | None) -> dict[str, object]:
    """Deserialize JSON string to dict."""
    if not value:
        return {}
    loaded = json.loads(value)
    if isinstance(loaded, dict):
        return loaded
    return {}


def loads_json_schedule(value: str | None) -> dict[str, dict[str, object]]:
    """Deserialize JSON string to dict[str, dict[str, object]] for schedules."""
    if not value:
        return {}
    loaded = json.loads(value)
    if isinstance(loaded, dict):
        return loaded
    return {}


def loads_json_dict(value: str | None) -> dict[str, dict[str, object]]:
    """Deserialize JSON string to dict[str, dict[str, object]]."""
    if not value:
        return {}
    loaded = json.loads(value)
    if isinstance(loaded, dict):
        return loaded
    return {}
