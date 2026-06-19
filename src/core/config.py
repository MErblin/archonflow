"""
ArchonFlow — Centralized Configuration via pydantic-settings.

All configuration is loaded from environment variables (or .env file) and
validated at startup. This ensures fail-fast behavior for missing or
malformed configuration values.

Usage:
    from src.core.config import get_settings
    settings = get_settings()
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Application deployment environment."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class LLMProvider(StrEnum):
    """Supported LLM provider backends."""

    OPENAI = "openai"
    AZURE_OPENAI = "azure_openai"
    ANTHROPIC = "anthropic"
    BEDROCK = "bedrock"
    OLLAMA = "ollama"


class VectorStoreProvider(StrEnum):
    """Supported vector store backends."""

    QDRANT = "qdrant"
    CHROMA = "chroma"


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Supports .env files via pydantic-settings. All secrets use SecretStr
    to prevent accidental logging of sensitive values.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    app_name: str = "archonflow"
    app_env: Environment = Environment.DEVELOPMENT
    debug: bool = True
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "DEBUG"

    # --- LLM Provider ---
    llm_provider: LLMProvider = LLMProvider.OPENAI
    llm_model: str = "gpt-4o"

    # OpenAI
    openai_api_key: SecretStr | None = None

    # Azure OpenAI
    azure_openai_api_key: SecretStr | None = None
    azure_openai_endpoint: str | None = None
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_deployment: str | None = None

    # Anthropic
    anthropic_api_key: SecretStr | None = None

    # Amazon Bedrock
    aws_region: str = "us-east-1"
    aws_access_key_id: SecretStr | None = None
    aws_secret_access_key: SecretStr | None = None
    bedrock_model_id: str = "anthropic.claude-v4"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"

    # --- Memory Layer (Mem0) ---
    mem0_api_key: SecretStr | None = None

    # --- Vector Store ---
    vector_store_provider: VectorStoreProvider = VectorStoreProvider.QDRANT
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: SecretStr | None = None

    # --- Database ---
    database_url: SecretStr = SecretStr(
        "sqlite+aiosqlite:///./archonflow.db"
    )

    # --- Redis ---
    redis_url: str = "redis://localhost:6379/0"

    # --- FastAPI ---
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # --- Streamlit ---
    streamlit_port: int = 8501

    # --- Observability ---
    logfire_token: SecretStr | None = None
    otel_exporter_otlp_endpoint: str | None = None

    # --- Security ---
    api_secret_key: SecretStr = SecretStr("change-me-to-a-random-secret-in-production")
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8501"]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """Parse CORS origins from a JSON string or return the list as-is."""
        if isinstance(v, str):
            import json

            return json.loads(v)  # type: ignore[no-any-return]
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env == Environment.PRODUCTION

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env == Environment.DEVELOPMENT


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Get cached application settings.

    Uses lru_cache to ensure settings are only loaded once and reused
    across the application lifecycle.
    """
    return Settings()
