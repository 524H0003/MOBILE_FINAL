"""Delivery provider adapters (mock + live AhaMove v3)."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol

import httpx

from app.config.settings import get_settings
from app.domain.enums import DeliveryProvider, DeliveryStatus
from app.domain.value_objects import Address, haversine_distance


class DeliveryProviderError(RuntimeError):
    """Raised when a delivery provider rejects a request."""

    def __init__(self, message: str, *, status_code: int | None = None, code: str | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


@dataclass(frozen=True, slots=True)
class DeliveryQuote:
    """Delivery quote from provider."""

    provider: DeliveryProvider
    fee: Decimal
    distance_km: Decimal
    estimated_duration_minutes: int


@dataclass(frozen=True, slots=True)
class DeliveryBooking:
    """Delivery booking result from provider."""

    provider_order_id: str
    status: DeliveryStatus
    driver_name: str | None = None
    driver_phone: str | None = None
    driver_vehicle: str | None = None
    driver_license_plate: str | None = None
    tracking_url: str | None = None
    estimated_pickup_at: str | None = None
    estimated_dropoff_at: str | None = None


class DeliveryProviderAdapter(Protocol):
    """Protocol for delivery provider adapters."""

    async def get_quote(
        self,
        *,
        pickup: Address,
        dropoff: Address,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryQuote:
        """Get delivery quote."""
        ...

    async def create_booking(
        self,
        *,
        order_id: uuid.UUID,
        pickup: Address,
        dropoff: Address,
        cod_amount: Decimal | None = None,
        notes: str | None = None,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryBooking:
        """Create delivery booking."""
        ...


class MockDeliveryAdapter:
    """Mock delivery provider adapter for development/testing."""

    def __init__(self, provider: DeliveryProvider) -> None:
        self.provider = provider

    async def get_quote(
        self,
        *,
        pickup: Address,
        dropoff: Address,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryQuote:
        """Get mock delivery quote based on distance."""
        # Calculate distance if both addresses carry coordinates
        if (
            pickup.latitude is not None
            and pickup.longitude is not None
            and dropoff.latitude is not None
            and dropoff.longitude is not None
        ):
            distance = Decimal(
                str(
                    haversine_distance(
                        pickup.latitude,
                        pickup.longitude,
                        dropoff.latitude,
                        dropoff.longitude,
                    )
                )
            )
        else:
            distance = Decimal("3.0")  # default 3km

        # Fee = base fee + distance fee
        base_fee = Decimal("15000")
        per_km = Decimal("5000")
        fee = base_fee + (distance * per_km)

        # Duration = 10 min base + 5 min per km
        duration = int(10 + (distance * Decimal("5")))

        return DeliveryQuote(
            provider=self.provider,
            fee=fee.quantize(Decimal("1")),
            distance_km=distance.quantize(Decimal("0.1")),
            estimated_duration_minutes=duration,
        )

    async def create_booking(
        self,
        *,
        order_id: uuid.UUID,
        pickup: Address,
        dropoff: Address,
        cod_amount: Decimal | None = None,
        notes: str | None = None,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryBooking:
        """Create mock delivery booking."""
        return DeliveryBooking(
            provider_order_id=f"MOCK-{self.provider.value}-{order_id.hex[:12].upper()}",
            status=DeliveryStatus.DRIVER_ASSIGNED,
            driver_name="Nguyễn Văn A (Mock)",
            driver_phone="0901234567",
            driver_vehicle="Xe máy",
            driver_license_plate="51B-12345",
            tracking_url=f"https://tracking.mock.com/{self.provider.value.lower()}/{order_id}",
        )


# AhaMove order status -> internal delivery status
_AHAMOVE_STATUS_MAP: dict[str, DeliveryStatus] = {
    "IDLE": DeliveryStatus.PENDING_DISPATCH,
    "ASSIGNING": DeliveryStatus.PENDING_DISPATCH,
    "ACCEPTED": DeliveryStatus.DRIVER_ASSIGNED,
    "IN PROCESS": DeliveryStatus.DRIVER_EN_ROUTE_TO_PICKUP,
    "PICKING": DeliveryStatus.DRIVER_EN_ROUTE_TO_PICKUP,
    "PICKED": DeliveryStatus.PICKED_UP,
    "DELIVERING": DeliveryStatus.IN_TRANSIT,
    "COMPLETED": DeliveryStatus.DELIVERED,
    "CANCELLED": DeliveryStatus.CANCELLED,
    "FAILED": DeliveryStatus.FAILED,
    "RETURNED": DeliveryStatus.FAILED,
}


def _ahamove_status(raw: str | None) -> DeliveryStatus:
    """Map an AhaMove order status onto the internal delivery status."""
    if not raw:
        return DeliveryStatus.PENDING_DISPATCH
    return _AHAMOVE_STATUS_MAP.get(raw.strip().upper(), DeliveryStatus.PENDING_DISPATCH)


def _ahamove_mobile(phone: str | None) -> str:
    """AhaMove expects a bare `84xxxxxxxxx` mobile number."""
    if not phone:
        return ""
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("84"):
        return digits
    if digits.startswith("0"):
        return "84" + digits[1:]
    return digits


class AhamoveDeliveryAdapter:
    """Live adapter for the AhaMove partner API v3.

    AhaMove requires a two-step auth flow: the partner API key is exchanged for a
    short-lived user token via ``POST /accounts/token``; every other call is then
    authenticated with ``Authorization: Bearer <token>``.
    """

    def __init__(self, provider: DeliveryProvider = DeliveryProvider.AHAMOVE) -> None:
        self.provider = provider
        settings = get_settings()
        self.base_url = settings.ahamove_base_url.rstrip("/")
        self.api_key = settings.ahamove_api_key
        self.mobile = settings.ahamove_mobile
        self.service_id = settings.ahamove_service_id
        self.payment_method = settings.ahamove_payment_method
        self.timeout = settings.ahamove_timeout_seconds
        self._pickup_name = settings.ahamove_pickup_name
        self._pickup_mobile = _ahamove_mobile(settings.ahamove_pickup_mobile)
        self._dropoff_name = settings.ahamove_dropoff_name
        self._dropoff_mobile = _ahamove_mobile(settings.ahamove_dropoff_mobile)
        self._token: str | None = None
        self._token_expires_at: float = 0.0

    # ------------------------------------------------------------------ auth
    async def _get_token(self, client: httpx.AsyncClient, *, force_refresh: bool = False) -> str:
        """Return a cached AhaMove token, creating a new one when needed."""
        now = time.monotonic()
        if not force_refresh and self._token and now < self._token_expires_at:
            return self._token

        response = await client.post(
            f"{self.base_url}/accounts/token",
            json={"mobile": self.mobile, "api_key": self.api_key},
            headers={"Content-Type": "application/json"},
        )
        data = self._parse(response)
        token = data.get("token")
        if not token:
            raise DeliveryProviderError("AhaMove did not return a token", status_code=response.status_code)
        self._token = str(token)
        # AhaMove tokens are JWTs valid for ~1 hour; refresh a little early.
        self._token_expires_at = now + 3000
        return self._token

    # --------------------------------------------------------------- helpers
    @staticmethod
    def _parse(response: httpx.Response) -> dict[str, Any]:
        """Decode a JSON response, raising a descriptive error on failure."""
        try:
            payload = response.json()
        except ValueError:
            payload = None
        if response.status_code >= 400:
            code = None
            message = f"AhaMove request failed ({response.status_code})"
            if isinstance(payload, dict):
                code = payload.get("code") or payload.get("error")
                message = payload.get("message") or payload.get("detail") or message
            raise DeliveryProviderError(str(message), status_code=response.status_code, code=code)
        if not isinstance(payload, dict):
            raise DeliveryProviderError("AhaMove returned an unexpected payload", status_code=response.status_code)
        return payload

    def _path_point(
        self,
        address: Address,
        *,
        name: str | None = None,
        mobile: str | None = None,
        remarks: str | None = None,
        cod: Decimal | None = None,
        tracking_number: str | None = None,
    ) -> dict[str, Any]:
        """Build one AhaMove ``path`` entry, defaulting to the dropoff contact."""
        point: dict[str, Any] = {
            "address": address.full_address(),
            "name": name or self._dropoff_name or "Khách hàng",
            "mobile": _ahamove_mobile(mobile or self._dropoff_mobile),
        }
        if address.latitude is not None and address.longitude is not None:
            point["lat"] = address.latitude
            point["lng"] = address.longitude
        if remarks:
            point["remarks"] = remarks
        if cod is not None and cod > 0:
            point["cod"] = int(cod)
        if tracking_number:
            point["tracking_number"] = tracking_number
        return point

    def _pickup_point(self, pickup: Address, *, remarks: str | None = None) -> dict[str, Any]:
        return self._path_point(
            pickup,
            name=self._pickup_name,
            mobile=self._pickup_mobile,
            remarks=remarks,
        )

    def _dropoff_point(
        self,
        dropoff: Address,
        *,
        name: str | None = None,
        mobile: str | None = None,
        remarks: str | None = None,
        cod: Decimal | None = None,
        tracking_number: str | None = None,
    ) -> dict[str, Any]:
        return self._path_point(
            dropoff,
            name=name,
            mobile=mobile,
            remarks=remarks,
            cod=cod,
            tracking_number=tracking_number,
        )

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """POST to AhaMove, refreshing the token once on 401."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            token = await self._get_token(client)
            response = await client.post(
                f"{self.base_url}{path}",
                json=payload,
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            )
            if response.status_code == 401:
                token = await self._get_token(client, force_refresh=True)
                response = await client.post(
                    f"{self.base_url}{path}",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                )
            return self._parse(response)

    # ------------------------------------------------------------------ API
    async def get_quote(
        self,
        *,
        pickup: Address,
        dropoff: Address,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryQuote:
        """Estimate the delivery fee via ``POST /orders/estimates``."""
        payload = {
            "order_time": 0,
            "path": [
                self._pickup_point(pickup),
                self._dropoff_point(dropoff, name=dropoff_name, mobile=dropoff_mobile),
            ],
            "services": [{"_id": self.service_id, "requests": []}],
            "payment_method": self.payment_method,
        }
        data = await self._post("/orders/estimates", payload)

        # The endpoint returns a list of estimates, one per requested service.
        estimates = data.get("estimates") if isinstance(data.get("estimates"), list) else data
        if isinstance(estimates, dict):
            estimates = [estimates]
        if not isinstance(estimates, list) or not estimates:
            raise DeliveryProviderError("AhaMove returned no delivery estimate")

        chosen = next(
            (item for item in estimates if isinstance(item, dict) and item.get("service_id") == self.service_id),
            estimates[0],
        )
        detail = chosen.get("data") if isinstance(chosen.get("data"), dict) else chosen
        if not isinstance(detail, dict):
            detail = {}
        total_fee = detail.get("total_fee", detail.get("total_price", 0))
        distance = detail.get("distance", 0)
        duration_seconds = detail.get("duration", 0)

        return DeliveryQuote(
            provider=self.provider,
            fee=Decimal(str(total_fee)).quantize(Decimal("1")),
            distance_km=Decimal(str(distance)).quantize(Decimal("0.1")),
            estimated_duration_minutes=max(1, round(float(duration_seconds) / 60)),
        )

    async def create_booking(
        self,
        *,
        order_id: uuid.UUID,
        pickup: Address,
        dropoff: Address,
        cod_amount: Decimal | None = None,
        notes: str | None = None,
        dropoff_name: str | None = None,
        dropoff_mobile: str | None = None,
    ) -> DeliveryBooking:
        """Create a real AhaMove order via ``POST /orders``."""
        tracking_number = f"ORD-{order_id.hex[:12].upper()}"
        payload: dict[str, Any] = {
            "order_time": 0,
            "path": [
                self._pickup_point(pickup, remarks=notes),
                self._dropoff_point(
                    dropoff,
                    name=dropoff_name,
                    mobile=dropoff_mobile,
                    remarks=notes,
                    cod=cod_amount,
                    tracking_number=tracking_number,
                ),
            ],
            "service_id": self.service_id,
            "requests": [],
            "payment_method": self.payment_method,
        }
        if notes:
            payload["remarks"] = notes

        data = await self._post("/orders", payload)
        order_detail = data.get("order") if isinstance(data.get("order"), dict) else {}
        if not isinstance(order_detail, dict):
            order_detail = {}

        return DeliveryBooking(
            provider_order_id=str(data.get("order_id") or order_detail.get("_id") or tracking_number),
            status=_ahamove_status(data.get("status") or order_detail.get("status")),
            driver_name=order_detail.get("supplier_name"),
            driver_phone=order_detail.get("supplier_mobile"),
            driver_vehicle=order_detail.get("supplier_vehicle_type"),
            driver_license_plate=order_detail.get("supplier_license_plate"),
            tracking_url=data.get("shared_link"),
        )


def get_delivery_adapter(provider: DeliveryProvider) -> DeliveryProviderAdapter:
    """Get delivery provider adapter based on configuration."""
    settings = get_settings()
    if settings.delivery_provider_mode.upper() != "LIVE":
        return MockDeliveryAdapter(provider)
    if provider == DeliveryProvider.AHAMOVE:
        return AhamoveDeliveryAdapter(provider)
    # Lalamove has no live implementation yet; fall back to the deterministic mock.
    return MockDeliveryAdapter(provider)
