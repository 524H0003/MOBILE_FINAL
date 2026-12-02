"""Review controller."""

from uuid import UUID

from fastapi import HTTPException, status

from app.api.controllers.base import BaseController
from app.api.controllers._typed import typed_get, typed_post
from app.api.deps.auth import CurrentUser, DbSession
from app.api.deps.pagination import PaginationDep
from app.api.schemas.common import Page
from app.api.schemas.reviews import ReviewCreate, ReviewResponse
from app.services.review import ReviewService

class ReviewController(BaseController):  # type: ignore[misc]
    """Review endpoints."""

    @typed_post("/{order_id}/reviews")
    async def create_review(
        self, order_id: UUID, request: ReviewCreate, session: DbSession, current_user: CurrentUser
    ) -> ReviewResponse:
        """Create a review for a delivered order."""
        service = ReviewService(session)
        try:
            review = await service.create_review(
                order_id=order_id,
                customer_id=current_user.id,
                rating=request.rating,
                comment=request.comment,
                images=request.images,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        return ReviewResponse.model_validate(review)

    @typed_get("/restaurants/{restaurant_id}/reviews")
    async def list_reviews(
        self, restaurant_id: UUID, session: DbSession, pagination: PaginationDep
    ) -> Page[ReviewResponse]:
        """List reviews for a restaurant."""
        service = ReviewService(session)
        reviews = await service.get_restaurant_reviews(restaurant_id, limit=pagination.limit, offset=pagination.offset)
        return Page.build(
            [ReviewResponse.model_validate(r) for r in reviews],
            total=len(reviews),
            page=pagination.page,
            size=pagination.limit,
        )
