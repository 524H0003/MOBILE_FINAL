"""Tests for deterministic mock external providers."""

from __future__ import annotations

import uuid
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.adapters.delivery import (
    AhamoveDeliveryAdapter,
    DeliveryBooking,
    DeliveryQuote,
    DeliveryProviderError,
    MockDeliveryAdapter,
    get_delivery_adapter,
)
from app.adapters.notification import (
    MockNotificationAdapter,
    NotificationResult,
    get_notification_adapter,
)
from app.adapters.payment import MockPaymentAdapter, PaymentResult, get_payment_adapter
from app.domain.enums import (
    DeliveryProvider,
    DeliveryStatus,
    OrderStatus,
    PaymentMethod,
    PaymentStatus,
)
from app.domain.value_objects import Address
from tests.factories import address


async def test_delivery_quote_uses_address_coordinates_when_available() -> None:
    """Quote computes distance-based fee and duration."""
    adapter = MockDeliveryAdapter(DeliveryProvider.LALAMOVE)
    pickup = address(latitude=10.0, longitude=106.0)
    dropoff = address(latitude=10.1, longitude=106.0)

    quote = await adapter.get_quote(
        pickup=pickup,
        dropoff=dropoff,
    )

    assert isinstance(quote, DeliveryQuote)
    assert quote.provider == DeliveryProvider.LALAMOVE
    assert quote.distance_km == Decimal("11.1")
    assert quote.fee == Decimal("70597")
    assert quote.estimated_duration_minutes == 65


async def test_delivery_quote_uses_default_distance() -> None:
    """Quote falls back to 3km when addresses carry no latitude/longitude."""
    adapter = MockDeliveryAdapter(DeliveryProvider.AHAMOVE)
    pickup = Address(address="A")
    dropoff = Address(address="B")

    quote = await adapter.get_quote(pickup=pickup, dropoff=dropoff)

    assert quote.distance_km == Decimal("3.0")
    assert quote.fee == Decimal("30000")
    assert quote.estimated_duration_minutes == 25


async def test_delivery_booking_is_deterministic() -> None:
    """Booking IDs and driver details are deterministic."""
    adapter = MockDeliveryAdapter(DeliveryProvider.AHAMOVE)
    order_id = uuid.UUID("12345678-1234-5678-1234-567812345678")

    booking = await adapter.create_booking(
        order_id=order_id,
        pickup=address(),
        dropoff=address(),
        cod_amount=Decimal("99000"),
        notes="Ring the bell",
    )

    assert isinstance(booking, DeliveryBooking)
    assert booking.provider_order_id == "MOCK-AHAMOVE-123456781234"
    assert booking.status == DeliveryStatus.DRIVER_ASSIGNED
    assert booking.driver_name == "Nguyễn Văn A (Mock)"
    assert booking.driver_phone == "0901234567"
    assert booking.driver_vehicle == "Xe máy"
    assert booking.driver_license_plate == "51B-12345"
    assert booking.tracking_url == f"https://tracking.mock.com/ahamove/{order_id}"


def test_delivery_adapter_factory() -> None:
    """Delivery adapter factory returns the mock adapter."""
    adapter = get_delivery_adapter(DeliveryProvider.LALAMOVE)
    assert isinstance(adapter, MockDeliveryAdapter)
    assert adapter.provider == DeliveryProvider.LALAMOVE


async def test_payment_adapter_results() -> None:
    """Payment adapter returns deterministic mock results."""
    adapter = MockPaymentAdapter()
    order_id = uuid.UUID("12345678-1234-5678-1234-567812345678")

    created = await adapter.create_payment(order_id=order_id, amount=Decimal("99000"), method=PaymentMethod.MOMO)
    assert isinstance(created, PaymentResult)
    assert created.transaction_id == "MOCK-PAY-123456781234"
    assert created.status == PaymentStatus.PROCESSING
    assert created.provider_response["method"] == "MOMO"
    assert created.provider_response["amount"] == "99000"

    confirmed = await adapter.confirm_payment(transaction_id=created.transaction_id)
    assert confirmed.status == PaymentStatus.COMPLETED
    assert confirmed.provider_response == {"provider": "MOCK", "status": "COMPLETED"}

    refunded = await adapter.refund_payment(transaction_id=created.transaction_id, amount=Decimal("99000"))
    assert refunded.status == PaymentStatus.REFUNDED
    assert refunded.provider_response["amount"] == "99000"


def test_payment_adapter_factory() -> None:
    """Payment adapter factory returns the mock adapter."""
    assert isinstance(get_payment_adapter(), MockPaymentAdapter)


async def test_notification_adapter_results() -> None:
    """Notification adapter returns deterministic mock message IDs."""
    adapter = MockNotificationAdapter()
    user_id = uuid.uuid4()
    order_id = uuid.UUID("12345678-1234-5678-1234-567812345678")

    order_notification = await adapter.send_order_status(
        user_id=user_id, order_id=order_id, status=OrderStatus.CONFIRMED
    )
    assert isinstance(order_notification, NotificationResult)
    assert order_notification.success is True
    assert order_notification.message_id == "MOCK-ORDER-123456781234-CONFIRMED"

    delivery_notification = await adapter.send_delivery_status(
        user_id=user_id, order_id=order_id, status=DeliveryStatus.IN_TRANSIT
    )
    assert delivery_notification.success is True
    assert delivery_notification.message_id == "MOCK-DELIVERY-123456781234-IN_TRANSIT"


def test_notification_adapter_factory() -> None:
    """Notification adapter factory returns the mock adapter."""
    assert isinstance(get_notification_adapter(), MockNotificationAdapter)


# =============================================================================
# AhamoveDeliveryAdapter tests (live adapter)
# =============================================================================


class TestAhamoveDeliveryAdapter:
    """Tests for the live AhaMove v3 delivery adapter."""

    @pytest.fixture
    def adapter(self) -> AhamoveDeliveryAdapter:
        """Create an AhamoveDeliveryAdapter with test settings."""
        with patch("app.adapters.delivery.get_settings") as mock_settings:
            mock_settings.return_value.ahamove_base_url = "https://partner-apistg.ahamove.com/v3"
            mock_settings.return_value.ahamove_api_key = "sk_test_fake_key"
            mock_settings.return_value.ahamove_mobile = "84900000000"
            mock_settings.return_value.ahamove_service_id = "SGN-BIKE"
            mock_settings.return_value.ahamove_payment_method = "CASH"
            mock_settings.return_value.ahamove_timeout_seconds = 20.0
            mock_settings.return_value.ahamove_pickup_name = "Nhà hàng"
            mock_settings.return_value.ahamove_pickup_mobile = "84900000001"
            mock_settings.return_value.ahamove_dropoff_name = "Khách hàng"
            mock_settings.return_value.ahamove_dropoff_mobile = "84900000002"
            return AhamoveDeliveryAdapter()

    @pytest.fixture
    def pickup(self) -> Address:
        return Address(address="123 Main St", latitude=10.7769, longitude=106.7009)

    @pytest.fixture
    def dropoff(self) -> Address:
        return Address(address="456 Oak Ave", latitude=10.7800, longitude=106.7100)

    @pytest.fixture
    def order_id(self) -> uuid.UUID:
        return uuid.UUID("12345678-1234-5678-1234-567812345678")

    async def test_get_token_caches_token(self, adapter: AhamoveDeliveryAdapter) -> None:
        """Token is cached and reused within expiry window."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": "test_token_123"}
        mock_client.post.return_value = mock_response

        # First call - should hit the API
        token1 = await adapter._get_token(mock_client)
        assert token1 == "test_token_123"
        assert mock_client.post.call_count == 1

        # Second call - should use cached token
        token2 = await adapter._get_token(mock_client)
        assert token2 == "test_token_123"
        assert mock_client.post.call_count == 1  # No additional call

    async def test_get_token_refreshes_on_expiry(self, adapter: AhamoveDeliveryAdapter) -> None:
        """Token is refreshed when expired."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": "test_token_123"}
        mock_client.post.return_value = mock_response

        # First call
        await adapter._get_token(mock_client)
        assert mock_client.post.call_count == 1

        # Manually expire the token
        adapter._token_expires_at = 0

        # Second call - should refresh
        await adapter._get_token(mock_client)
        assert mock_client.post.call_count == 2

    async def test_get_token_force_refresh(self, adapter: AhamoveDeliveryAdapter) -> None:
        """Force refresh bypasses cache."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"token": "test_token_123"}
        mock_client.post.return_value = mock_response

        await adapter._get_token(mock_client)
        await adapter._get_token(mock_client, force_refresh=True)
        assert mock_client.post.call_count == 2

    async def test_get_token_raises_on_failure(self, adapter: AhamoveDeliveryAdapter) -> None:
        """Raises DeliveryProviderError when token endpoint fails."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 401
        mock_response.json.return_value = {"code": "INVALID_API_KEY", "message": "Invalid API key"}
        mock_client.post.return_value = mock_response

        with pytest.raises(DeliveryProviderError) as exc_info:
            await adapter._get_token(mock_client)
        assert exc_info.value.status_code == 401
        assert exc_info.value.code == "INVALID_API_KEY"

    async def test_get_token_raises_on_missing_token(self, adapter: AhamoveDeliveryAdapter) -> None:
        """Raises DeliveryProviderError when response lacks token."""
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": "no token here"}
        mock_client.post.return_value = mock_response

        with pytest.raises(DeliveryProviderError) as exc_info:
            await adapter._get_token(mock_client)
        assert "did not return a token" in str(exc_info.value)

    async def test_parse_raises_on_http_error(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_parse raises DeliveryProviderError on HTTP error status."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 400
        mock_response.json.return_value = {"code": "BAD_REQUEST", "message": "Invalid payload"}

        with pytest.raises(DeliveryProviderError) as exc_info:
            adapter._parse(mock_response)
        assert exc_info.value.status_code == 400
        assert exc_info.value.code == "BAD_REQUEST"

    async def test_parse_raises_on_non_json(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_parse raises DeliveryProviderError on non-JSON response."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Not JSON")

        with pytest.raises(DeliveryProviderError) as exc_info:
            adapter._parse(mock_response)
        assert "unexpected payload" in str(exc_info.value)

    async def test_get_quote_success(self, adapter: AhamoveDeliveryAdapter, pickup: Address, dropoff: Address) -> None:
        """get_quote returns DeliveryQuote on successful API response."""
        with patch.object(adapter, "_post") as mock_post:
            mock_post.return_value = {
                "estimates": [
                    {
                        "service_id": "SGN-BIKE",
                        "data": {
                            "total_fee": 50000,
                            "distance": 5.5,
                            "duration": 1800,
                        },
                    }
                ]
            }

            quote = await adapter.get_quote(pickup=pickup, dropoff=dropoff)

        assert isinstance(quote, DeliveryQuote)
        assert quote.provider == DeliveryProvider.AHAMOVE
        assert quote.fee == Decimal("50000")
        assert quote.distance_km == Decimal("5.5")
        assert quote.estimated_duration_minutes == 30

    async def test_get_quote_raises_on_no_estimates(self, adapter: AhamoveDeliveryAdapter, pickup: Address, dropoff: Address) -> None:
        """get_quote raises when API returns no estimates."""
        with patch.object(adapter, "_post") as mock_post:
            mock_post.return_value = {"estimates": []}

            with pytest.raises(DeliveryProviderError) as exc_info:
                await adapter.get_quote(pickup=pickup, dropoff=dropoff)
        assert "no delivery estimate" in str(exc_info.value)

    async def test_get_quote_retries_on_401(self, adapter: AhamoveDeliveryAdapter, pickup: Address, dropoff: Address) -> None:
        """get_quote retries with fresh token on 401."""
        # Create mock responses for the httpx client
        token_response1 = MagicMock(spec=httpx.Response)
        token_response1.status_code = 200
        token_response1.json.return_value = {"token": "token_1"}

        quote_response_401 = MagicMock(spec=httpx.Response)
        quote_response_401.status_code = 401
        quote_response_401.json.return_value = {"code": "TOKEN_EXPIRED", "message": "Token expired"}

        token_response2 = MagicMock(spec=httpx.Response)
        token_response2.status_code = 200
        token_response2.json.return_value = {"token": "token_2"}

        quote_response_success = MagicMock(spec=httpx.Response)
        quote_response_success.status_code = 200
        quote_response_success.json.return_value = {
            "estimates": [
                {
                    "service_id": "SGN-BIKE",
                    "data": {"total_fee": 50000, "distance": 5.5, "duration": 1800},
                }
            ]
        }

        # Create mock client that acts as async context manager
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = None
        mock_client.post.side_effect = [
            token_response1, quote_response_401,
            token_response2, quote_response_success,
        ]

        with patch("httpx.AsyncClient", return_value=mock_client):
            quote = await adapter.get_quote(pickup=pickup, dropoff=dropoff)

        assert quote.fee == Decimal("50000")
        assert mock_client.post.call_count == 4

    async def test_create_booking_success(self, adapter: AhamoveDeliveryAdapter, pickup: Address, dropoff: Address, order_id: uuid.UUID) -> None:
        """create_booking returns DeliveryBooking on successful API response."""
        with patch.object(adapter, "_post") as mock_post:
            mock_post.return_value = {
                "order_id": "AHAMOVE-123456",
                "status": "ACCEPTED",
                "order": {
                    "_id": "AHAMOVE-123456",
                    "supplier_name": "Nguyễn Văn B",
                    "supplier_mobile": "0901234567",
                    "supplier_vehicle_type": "Xe máy",
                    "supplier_license_plate": "51B-12345",
                },
                "shared_link": "https://tracking.ahamove.com/AHAMOVE-123456",
            }

            booking = await adapter.create_booking(
                order_id=order_id,
                pickup=pickup,
                dropoff=dropoff,
                cod_amount=Decimal("100000"),
                notes="Ring the bell",
            )

        assert isinstance(booking, DeliveryBooking)
        assert booking.provider_order_id == "AHAMOVE-123456"
        assert booking.status == DeliveryStatus.DRIVER_ASSIGNED
        assert booking.driver_name == "Nguyễn Văn B"
        assert booking.driver_phone == "0901234567"
        assert booking.driver_vehicle == "Xe máy"
        assert booking.driver_license_plate == "51B-12345"
        assert booking.tracking_url == "https://tracking.ahamove.com/AHAMOVE-123456"

    async def test_create_booking_retries_on_401(self, adapter: AhamoveDeliveryAdapter, pickup: Address, dropoff: Address, order_id: uuid.UUID) -> None:
        """create_booking retries with fresh token on 401."""
        token_response1 = MagicMock(spec=httpx.Response)
        token_response1.status_code = 200
        token_response1.json.return_value = {"token": "token_1"}

        booking_response_401 = MagicMock(spec=httpx.Response)
        booking_response_401.status_code = 401
        booking_response_401.json.return_value = {"code": "TOKEN_EXPIRED", "message": "Token expired"}

        token_response2 = MagicMock(spec=httpx.Response)
        token_response2.status_code = 200
        token_response2.json.return_value = {"token": "token_2"}

        booking_response_success = MagicMock(spec=httpx.Response)
        booking_response_success.status_code = 200
        booking_response_success.json.return_value = {
            "order_id": "AHAMOVE-123456",
            "status": "ACCEPTED",
            "order": {"_id": "AHAMOVE-123456"},
            "shared_link": "https://tracking.ahamove.com/AHAMOVE-123456",
        }

        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.__aenter__.return_value = mock_client
        mock_client.__aexit__.return_value = None
        mock_client.post.side_effect = [
            token_response1, booking_response_401,
            token_response2, booking_response_success,
        ]

        with patch("httpx.AsyncClient", return_value=mock_client):
            booking = await adapter.create_booking(
                order_id=order_id,
                pickup=pickup,
                dropoff=dropoff,
            )
        assert booking.provider_order_id == "AHAMOVE-123456"
        assert mock_client.post.call_count == 4

    async def test_path_point_includes_coordinates(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_path_point includes lat/lng when address has coordinates."""
        address_with_coords = Address(address="123 Main St", latitude=10.7769, longitude=106.7009)
        point = adapter._path_point(address_with_coords, name="Test", mobile="84900000000")

        assert point["address"] == "123 Main St"
        assert point["name"] == "Test"
        assert point["mobile"] == "84900000000"
        assert point["lat"] == 10.7769
        assert point["lng"] == 106.7009

    async def test_path_point_excludes_coordinates_when_missing(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_path_point excludes lat/lng when address lacks coordinates."""
        address_no_coords = Address(address="123 Main St")
        point = adapter._path_point(address_no_coords, name="Test", mobile="84900000000")

        assert point["address"] == "123 Main St"
        assert "lat" not in point
        assert "lng" not in point

    async def test_path_point_includes_cod_when_positive(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_path_point includes COD when amount > 0."""
        address = Address(address="123 Main St")
        point = adapter._path_point(address, name="Test", mobile="84900000000", cod=Decimal("100000"))

        assert point["cod"] == 100000

    async def test_path_point_excludes_cod_when_zero_or_none(self, adapter: AhamoveDeliveryAdapter) -> None:
        """_path_point excludes COD when amount is 0 or None."""
        address = Address(address="123 Main St")
        point_zero = adapter._path_point(address, name="Test", mobile="84900000000", cod=Decimal("0"))
        point_none = adapter._path_point(address, name="Test", mobile="84900000000", cod=None)

        assert "cod" not in point_zero
        assert "cod" not in point_none

    async def test_ahamove_mobile_normalization(self) -> None:
        """_ahamove_mobile normalizes various phone formats to 84xxxxxxxxx."""
        from app.adapters.delivery import _ahamove_mobile

        assert _ahamove_mobile("0901234567") == "84901234567"
        assert _ahamove_mobile("84901234567") == "84901234567"
        assert _ahamove_mobile("+84901234567") == "84901234567"
        assert _ahamove_mobile("090 123 4567") == "84901234567"
        assert _ahamove_mobile("090-123-4567") == "84901234567"
        assert _ahamove_mobile("") == ""
        assert _ahamove_mobile(None) == ""

    async def test_ahamove_status_mapping(self) -> None:
        """_ahamove_status maps AhaMove statuses to internal statuses."""
        from app.adapters.delivery import _ahamove_status
        from app.domain.enums import DeliveryStatus

        assert _ahamove_status("IDLE") == DeliveryStatus.PENDING_DISPATCH
        assert _ahamove_status("ASSIGNING") == DeliveryStatus.PENDING_DISPATCH
        assert _ahamove_status("ACCEPTED") == DeliveryStatus.DRIVER_ASSIGNED
        assert _ahamove_status("IN PROCESS") == DeliveryStatus.DRIVER_EN_ROUTE_TO_PICKUP
        assert _ahamove_status("PICKING") == DeliveryStatus.DRIVER_EN_ROUTE_TO_PICKUP
        assert _ahamove_status("PICKED") == DeliveryStatus.PICKED_UP
        assert _ahamove_status("DELIVERING") == DeliveryStatus.IN_TRANSIT
        assert _ahamove_status("COMPLETED") == DeliveryStatus.DELIVERED
        assert _ahamove_status("CANCELLED") == DeliveryStatus.CANCELLED
        assert _ahamove_status("FAILED") == DeliveryStatus.FAILED
        assert _ahamove_status("RETURNED") == DeliveryStatus.FAILED
        assert _ahamove_status("UNKNOWN") == DeliveryStatus.PENDING_DISPATCH
        assert _ahamove_status(None) == DeliveryStatus.PENDING_DISPATCH
        assert _ahamove_status("") == DeliveryStatus.PENDING_DISPATCH
