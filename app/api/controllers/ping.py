"""Ping controller for testing fastapi-controller integration."""

from typing import TYPE_CHECKING, Any


from app.api.controllers.base import BaseController
from app.api.controllers._typed import typed_get

if TYPE_CHECKING:
    from fastapi_controller.controller_utils import ControllerBase as ControllerBaseType
else:
    ControllerBaseType = object

class PingController(BaseController):  # type: ignore[misc]
    """Simple ping controller."""

    @typed_get("/")
    async def ping(self) -> dict[str, str]:
        """Ping endpoint."""
        return {"message": "pong"}

    @typed_get("/version")
    async def version(self) -> dict[str, str]:
        """Version endpoint."""
        return {"version": "0.1.0"}
