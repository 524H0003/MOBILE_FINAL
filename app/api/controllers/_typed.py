"""Typed wrappers around the untyped ``fastapi_controller`` route decorators.

``fastapi_controller`` exposes ``controller.get/post/patch/delete`` as plain
``Callable[..., Any]``, so every controller module used to re-declare four
``cast``-wrapped aliases. They live here once instead.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar, cast

from fastapi_controller import controller

F = TypeVar("F", bound=Callable[..., Any])

def typed_get(path: str) -> Callable[[F], F]:
    """Typed wrapper for ``controller.get``."""
    return cast(Callable[[F], F], controller.get(path))

def typed_post(path: str) -> Callable[[F], F]:
    """Typed wrapper for ``controller.post``."""
    return cast(Callable[[F], F], controller.post(path))

def typed_patch(path: str) -> Callable[[F], F]:
    """Typed wrapper for ``controller.patch``."""
    return cast(Callable[[F], F], controller.patch(path))

def typed_delete(path: str) -> Callable[[F], F]:
    """Typed wrapper for ``controller.delete``."""
    return cast(Callable[[F], F], controller.delete(path))