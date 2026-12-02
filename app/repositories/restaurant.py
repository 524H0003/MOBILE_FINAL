"""Restaurant repository implementation."""

from __future__ import annotations

import uuid
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities import Restaurant as DomainRestaurant
from app.orm.models import Restaurant as RestaurantModel
from app.orm.models import Review as ReviewModel
from app.repositories.base import BaseRepository
from app.repositories.mappers import (
    dumps_json,
    dumps_json_schedule,
    loads_json_dict,
    loads_json_schedule,
    money_required,
    phone,
)


class RestaurantRepository(BaseRepository[DomainRestaurant, RestaurantModel]):
    """Restaurant repository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, RestaurantModel)

    def _to_domain(self, model: RestaurantModel) -> DomainRestaurant:
        return DomainRestaurant(
            id=model.id,
            created_at=model.created_at,
            updated_at=model.updated_at,
            owner_id=model.owner_id,
            name=model.name,
            description=model.description,
            address=model.address,
            phone=phone(model.phone),
            email=model.email,
            logo_url=model.logo_url,
            cover_image_url=model.cover_image_url,
            is_active=model.is_active,
            opening_time=model.opening_time,
            closing_time=model.closing_time,
            min_order_amount=money_required(model.min_order_amount),
            delivery_fee=money_required(model.delivery_fee),
            delivery_radius_km=model.delivery_radius_km,
            rating=model.rating,
            total_reviews=model.total_reviews,
            status=model.status,
            busy_until=model.busy_until,
            weekly_schedule=loads_json_schedule(model.weekly_schedule),
            custom_schedules=list(loads_json_dict(model.custom_schedules).get("items", []) or []),  # type: ignore[arg-type]
        )

    def _to_model(self, entity: DomainRestaurant) -> RestaurantModel:
        return RestaurantModel(
            id=entity.id,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
            owner_id=entity.owner_id,
            name=entity.name,
            description=entity.description,
            address=entity.address,
            phone=entity.phone.number,
            email=entity.email,
            logo_url=entity.logo_url,
            cover_image_url=entity.cover_image_url,
            is_active=entity.is_active,
            opening_time=entity.opening_time,
            closing_time=entity.closing_time,
            min_order_amount=entity.min_order_amount.amount,
            delivery_fee=entity.delivery_fee.amount,
            delivery_radius_km=entity.delivery_radius_km,
            rating=entity.rating,
            total_reviews=entity.total_reviews,
            status=entity.status,
            busy_until=entity.busy_until,
            weekly_schedule=dumps_json_schedule(entity.weekly_schedule),
            custom_schedules=dumps_json({"items": entity.custom_schedules} if entity.custom_schedules else None),
        )

    async def get_by_owner(self, owner_id: uuid.UUID, *, limit: int = 100, offset: int = 0) -> list[DomainRestaurant]:
        stmt = select(RestaurantModel).where(RestaurantModel.owner_id == owner_id).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return [self._to_domain(model) for model in result.scalars().all()]

    async def list_active(self, *, limit: int = 100, offset: int = 0) -> list[DomainRestaurant]:
        stmt = select(RestaurantModel).where(RestaurantModel.is_active.is_(True)).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return [self._to_domain(model) for model in result.scalars().all()]

    async def recalculate_rating(self, restaurant_id: uuid.UUID) -> DomainRestaurant | None:
        """Recalculate and update restaurant rating based on all reviews."""
        # Get the restaurant
        restaurant = await self.get(restaurant_id)
        if not restaurant:
            return None

        # Get all reviews for this restaurant
        stmt = select(ReviewModel).where(ReviewModel.restaurant_id == restaurant_id)
        result = await self._session.execute(stmt)
        reviews = result.scalars().all()

        if not reviews:
            # No reviews - reset to defaults
            restaurant.rating = Decimal("0.0")
            restaurant.total_reviews = 0
        else:
            # Calculate average rating
            total_rating = sum(review.rating for review in reviews)
            avg_rating = Decimal(str(total_rating)) / Decimal(str(len(reviews)))
            # Round to 1 decimal place
            restaurant.rating = avg_rating.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
            restaurant.total_reviews = len(reviews)

        restaurant.touch()
        return await self.update(restaurant)
