"""Application configuration loaded from environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Service
    app_name: str = "Hermes Enterprise"
    environment: Literal["local", "dev", "prod"] = "local"
    debug: bool = False
    log_level: str = "INFO"

    # Database
    database_url: str = "postgresql+asyncpg://hermes:hermes@localhost:5432/hermes_enterprise"

    # GCS Artifacts
    gcs_bucket_name: str = "hermes-enterprise-artifacts"

    # Identity
    # In prod, IAP sets X-Goog-Authenticated-User-Email.
    # In local/dev, X-Debug-Email is accepted when auto_provision enabled.
    iap_header: str = "X-Goog-Authenticated-User-Email"
    debug_email_header: str = "X-Debug-Email"
    auto_provision_employees: bool = True  # set False in prod

    # Hermes worker
    hermes_execution_mode: Literal["mock", "cli"] = "mock"
    hermes_base_url: str = ""  # used in cli mode for remote hermes instance
    hermes_api_key: str = ""

    # Worker
    worker_poll_interval: float = 5.0
    worker_max_concurrent: int = 3

    # Observability
    otel_backend_otlp_endpoint: str = ""
    otel_service_name: str = "hermes-enterprise-api"

    # Auth
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""

    # Model provider (passed through to hermes cli)
    hermes_model_provider: str = "mock"
    hermes_model_name: str = "mock"


settings = Settings()
