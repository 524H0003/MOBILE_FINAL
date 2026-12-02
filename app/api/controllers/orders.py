"""Order controller."""

from collections.abc import Callable
from typing import Any, TypeVar, cast
from uuid import UUID

from fastapi import HTTPException, status
from fastapi_controller import controller

from app.api.controllers.base import BaseController
from app.api.deps.auth import CurrentUser, DbSession
from app.api.deps.pagination import PaginationDep
from app.api.schemas.common import Page
from app.api.schemas.orders import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
    OrderSummaryResponse,
)
from app.domain.enums import PaymentStatus, UserRole
from app.repositories.payment import PaymentRepository
from app.repositories.restaurant import RestaurantRepository
from app.services.order import OrderItemInput, OrderService

F = TypeVar("F", bound=Callable[..., Any])


async def _order_response_context(session: DbSession, order: Any) -> tuple[str, PaymentStatus]:
    restaurant_repo = RestaurantRepository(session)
    payment_repo = PaymentRepository(session)
    restaurant = await restaurant_repo.get(order.restaurant_id)
    payment = await payment_repo.get_by_order(order.id)
    return (
        restaurant.name if restaurant else "",
        payment.status if payment else PaymentStatus.PENDING,
    )


def _order_response(order: Any, restaurant_name: str, payment_status: PaymentStatus) -> OrderResponse:
    """Build an order response from the entity plus joined context."""
    return OrderResponse.model_validate(
        {
            "id": order.id,
            "customer_id": order.customer_id,
            "restaurant_id": order.restaurant_id,
            "restaurant_name": restaurant_name,
            "status": order.status,
            "payment_status": payment_status,
            "items": order.items,
            "subtotal": order.subtotal,
            "discount_amount": order.discount_amount,
            "delivery_fee": order.delivery_fee,
            "total_amount": order.total_amount,
            "delivery_address": order.delivery_address,
            "delivery_provider": order.delivery_provider,
            "promotion_code": order.promotion_code,
            "notes": order.customer_note,
            "scheduled_for": getattr(order, "scheduled_for", None),
            "created_at": order.created_at,
            "updated_at": order.updated_at,
        }
    )


def _order_summary(order: Any, restaurant_name: str, payment_status: PaymentStatus) -> OrderSummaryResponse:
    """Build an order summary response from the entity plus joined context."""
    return OrderSummaryResponse.model_validate(
        {
            "id": order.id,
            "restaurant_name": restaurant_name,
            "status": order.status,
            "payment_status": payment_status,
            "total_amount": order.total_amount,
            "created_at": order.created_at,
        }
    )


def typed_get(path: str) -> Callable[[F], F]:
    """Typed wrapper for controller.get."""
    return cast(Callable[[F], F], controller.get(path))


def typed_post(path: str) -> Callable[[F], F]:
    """Typed wrapper for controller.post."""
    return cast(Callable[[F], F], controller.post(path))


def typed_patch(path: str) -> Callable[[F], F]:
    """Typed wrapper for controller.patch."""
    return cast(Callable[[F], F], controller.patch(path))


class OrderController(BaseController):  # type: ignore[misc]
    """Order endpoints."""

    @typed_post("/")
    async def create_order(self, request: OrderCreate, session: DbSession, current_user: CurrentUser) -> OrderResponse:
        """Create a new order."""
        service = OrderService(session)
        items: list[OrderItemInput] = [
            {
                "menu_item_id": item.menu_item_id,
                "quantity": item.quantity,
                "special_instructions": item.special_instructions,
                "modifier_ids": item.modifier_ids,
            }
            for item in request.items
        ]
        try:
            order = await service.create_order(
                customer_id=current_user.id,
                restaurant_id=request.restaurant_id,
                items=items,
                delivery_address=request.delivery_address,
                promotion_code=request.promotion_code,
                delivery_provider=request.delivery_provider,
                notes=request.notes,
                scheduled_for=request.scheduled_for,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        restaurant_name, payment_status = await _order_response_context(session, order)
        return _order_response(order, restaurant_name, payment_status)

    @typed_get("/{order_id}")
    async def get_order(self, order_id: UUID, session: DbSession, current_user: CurrentUser) -> OrderResponse:
        """Get order by ID."""
        service = OrderService(session)
        order = await service.get_order(order_id)
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
        if order.customer_id != current_user.id and current_user.role != UserRole.STAFF:
            restaurant = await RestaurantRepository(session).get(order.restaurant_id)
            owns_restaurant = (
                current_user.role == UserRole.OWNER
                and restaurant is not None
                and restaurant.owner_id == current_user.id
            )
            if not owns_restaurant:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        restaurant_name, payment_status = await _order_response_context(session, order)
        return _order_response(order, restaurant_name, payment_status)

    @typed_get("/")
    async def list_orders(
        self, session: DbSession, current_user: CurrentUser, pagination: PaginationDep
    ) -> Page[OrderSummaryResponse]:
        """List orders for current user."""
        service = OrderService(session)
        if current_user.role == UserRole.STAFF:
            orders = await service.list_all_orders(limit=pagination.limit, offset=pagination.offset)
        elif current_user.role == UserRole.OWNER:
            shops = await RestaurantRepository(session).get_by_owner(current_user.id)
            orders = []
            for shop in shops:
                orders.extend(
                    await service.get_restaurant_orders(shop.id, limit=pagination.limit, offset=pagination.offset)
                )
            orders.sort(key=lambda o: o.created_at, reverse=True)
        else:
            orders = await service.get_customer_orders(
                current_user.id, limit=pagination.limit, offset=pagination.offset
            )
        mapped: list[OrderSummaryResponse] = []
        for order in orders:
            restaurant_name, payment_status = await _order_response_context(session, order)
            mapped.append(_order_summary(order, restaurant_name, payment_status))
        return Page.build(mapped, total=len(orders), page=pagination.page, size=pagination.limit)

    @typed_patch("/{order_id}/status")
    async def update_order_status(
        self,
        order_id: UUID,
        request: OrderStatusUpdate,
        session: DbSession,
        current_user: CurrentUser,
    ) -> OrderResponse:
        """Update order status (restaurant/staff only)."""
        if current_user.role not in (UserRole.OWNER, UserRole.STAFF):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not allowed")
        service = OrderService(session)
        try:
            order = await service.update_order_status(order_id, request.status, request.reason)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        restaurant_name, payment_status = await _order_response_context(session, order)
        return _order_response(order, restaurant_name, payment_status)

    @typed_post("/{order_id}/reorder")
    async def reorder(self, order_id: UUID, session: DbSession, current_user: CurrentUser) -> OrderResponse:
        """Reorder a previous delivered order."""
        service = OrderService(session)
        try:
            order = await service.reorder(order_id, current_user.id)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        restaurant_name, payment_status = await _order_response_context(session, order)
        return _order_response(order, restaurant_name, payment_status)
