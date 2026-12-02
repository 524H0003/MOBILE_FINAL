"""Application settings using Pydantic Settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "Mobile Final - D2C F&B Platform"
    app_version: str = "0.1.0"
    debug: bool = False
    environment: str = "development"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1

    # Database
    database_url: str = "sqlite+aiosqlite:///./app.db"
    database_echo: bool = False

    # Security
    secret_key: str = Field(..., min_length=32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # CORS
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])
    cors_allow_credentials: bool = True
    cors_allow_methods: list[str] = Field(default_factory=lambda: ["*"])
    cors_allow_headers: list[str] = Field(default_factory=lambda: ["*"])

    # Delivery Providers (Mock by default; set LIVE to use HTTP adapters)
    delivery_provider_mode: str = "LIVE"

    # AhaMove partner API v3 (https://partner-apistg.ahamove.com/v3 for staging)
    ahamove_base_url: str = "https://partner-apistg.ahamove.com/v3"
    ahamove_api_key: str = Field(default="sk_test_CHANGE_ME_IN_PRODUCTION", description="AhaMove API key - MUST be set via environment variable in production")
    ahamove_api_secret: str = Field(default="mock_ahamove_secret", description="AhaMove API secret - MUST be set via environment variable in production")
    # Mobile number registered with the AhaMove partner account (required to mint a token).
    ahamove_mobile: str = "84900000000"
    # Service id = city code + service group, e.g. SGN-BIKE, SGN-ECO, SGN-TRUCK-500.
    ahamove_service_id: str = "SGN-BIKE"
    ahamove_payment_method: str = "CASH"
    ahamove_timeout_seconds: float = 20.0
    # Contact info sent to AhaMove for the pickup / dropoff path points.
    ahamove_pickup_name: str = "Nhà hàng"
    ahamove_pickup_mobile: str = "84900000001"
    ahamove_dropoff_name: str = "Khách hàng"
    ahamove_dropoff_mobile: str = "84900000002"

    lalamove_api_key: str = "mock_lalamove_key"
    lalamove_api_secret: str = "mock_lalamove_secret"
    lalamove_base_url: str = "https://api.lalamove.com/v2"

    # Payment provider settings
    payment_provider: str = "MOCK"
    payment_api_key: str = "mock_payment_key"
    payment_api_secret: str = "mock_payment_secret"
    payment_base_url: str = "https://api.payment.mock/v1"

    # Notification provider settings
    notification_provider: str = "MOCK"
    notification_api_key: str = "mock_notification_key"
    notification_base_url: str = "https://api.notification.mock/v1"

    # Pagination
    default_page_size: int = 20
    max_page_size: int = 100

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window_seconds: int = 60


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings(secret_key="your-super-secret-key-change-in-production-min-32-chars")
