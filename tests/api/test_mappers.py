"""Schema-from-entity (model_validate) tests, replacing removed API mappers."""

from __future__ import annotations

from decimal import Decimal

from app.api.schemas.categories import CategoryResponse
from app.api.schemas.common import Page
from app.api.schemas.deliveries import DeliveryResponse
from app.api.schemas.menu_items import MenuItemResponse
from app.api.schemas.orders import OrderResponse, OrderSummaryResponse
from app.api.schemas.payments import PaymentResponse
from app.api.schemas.restaurants import RestaurantResponse, RestaurantSummaryResponse
from app.api.schemas.reviews import ReviewResponse
from app.api.schemas.users import UserResponse
from app.domain.enums import PaymentStatus, RestaurantStatus
from tests.factories import (
    create_category,
    create_delivery,
    create_menu_item,
    create_order,
    create_payment,
    create_restaurant,
    create_review,
    create_user,
)


async def test_map_user(session) -> None:
    """User schema validates directly from the entity."""
    user = await create_user(session, full_name="Test User")

    response = UserResponse.model_validate(user)

    assert response.id == user.id
    assert response.phone == user.phone.number
    assert response.full_name == "Test User"


async def test_map_restaurant(session) -> None:
    """Restaurant schema validates from the entity and derives status."""
    restaurant = await create_restaurant(session, delivery_fee=Decimal("30000"))

    response = RestaurantResponse.model_validate(restaurant)
    summary = RestaurantSummaryResponse.model_validate(restaurant)

    assert response.address["address"] == restaurant.address.address
    assert response.delivery_fee == Decimal("30000.00")
    assert summary.id == restaurant.id
    assert summary.status == RestaurantStatus.ACTIVE

    inactive = restaurant.model_copy(update={"is_active": False})
    assert RestaurantResponse.model_validate(inactive).status == RestaurantStatus.SUSPENDED


async def test_map_category_and_menu_item(session) -> None:
    """Catalog schemas preserve identifiers and money values."""
    restaurant = await create_restaurant(session)
    category = await create_category(session, restaurant_id=restaurant.id)
    item = await create_menu_item(
        session,
        restaurant_id=restaurant.id,
        category_id=category.id,
        price=Decimal("50000"),
        original_price=Decimal("45000"),
    )

    category_response = CategoryResponse.model_validate(category)
    item_response = MenuItemResponse.model_validate(item)

    assert category_response.restaurant_id == restaurant.id
    assert item_response.category_id == category.id
    assert item_response.price == Decimal("50000.00")
    assert item_response.is_featured is False


async def test_map_order_and_summary(session) -> None:
    """Order schemas include items, totals, and address details."""
    order = await create_order(session, customer_note="Leave at door")

    response = OrderResponse.model_validate(
        {**order.model_dump(), "restaurant_name": "Test Restaurant", "payment_status": PaymentStatus.COMPLETED}
    )
    summary = OrderSummaryResponse.model_validate(
        {**order.model_dump(), "restaurant_name": "Test Restaurant", "payment_status": PaymentStatus.PENDING}
    )

    assert response.restaurant_name == "Test Restaurant"
    assert response.payment_status == PaymentStatus.COMPLETED
    assert len(response.items) == 1
    assert response.total_amount == Decimal("80000.00")
    assert response.delivery_address["latitude"] == Decimal("10.0")
    assert response.notes == "Leave at door"
    assert response.scheduled_for is None
    assert summary.total_amount == Decimal("80000.00")


async def test_map_payment(session) -> None:
    """Payment schema validates from the entity."""
    order = await create_order(session)
    payment = await create_payment(session, order_id=order.id)

    response = PaymentResponse.model_validate(payment)

    assert response.amount == order.total_amount.amount
    assert response.transaction_id == "MOCK-TXN-123"


async def test_map_delivery(session) -> None:
    """Delivery schema flattens addresses and leaves estimates empty."""
    order = await create_order(session)
    delivery = await create_delivery(session, order_id=order.id, tracking_url="https://tracking.mock")

    response = DeliveryResponse.model_validate(delivery)

    assert response.order_id == order.id
    assert response.tracking_url == "https://tracking.mock"
    assert response.pickup_address["address"] == "Restaurant Street"
    assert response.dropoff_address["address"] == delivery.dropoff_address.address
    assert response.fee == Decimal("30000.00")
    assert response.estimated_pickup_at is None
    assert response.estimated_dropoff_at is None


async def test_map_review(session) -> None:
    """Review schema validates from the entity."""
    order = await create_order(session)
    review = await create_review(
        session,
        order_id=order.id,
        customer_id=order.customer_id,
        restaurant_id=order.restaurant_id,
    )

    response = ReviewResponse.model_validate({**review.model_dump(), "customer_name": "Customer"})

    assert response.customer_name == "Customer"
    assert response.rating == 5
    assert response.comment == "Great food"


def test_page_build() -> None:
    """Page.build computes total page count."""
    page = Page.build([1, 2, 3], total=7, page=2, size=3)

    assert page.items == [1, 2, 3]
    assert page.total == 7
    assert page.pages == 3
    assert Page.build([], total=0, page=1, size=0).pages == 0
