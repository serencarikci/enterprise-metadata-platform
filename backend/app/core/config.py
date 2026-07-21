from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from pydantic_settings.sources import JsonConfigSettingsSource


def resolve_config_path() -> Path:
    """Locate JSON config: EMP_CONFIG_PATH, then config/config.env candidates."""
    override = os.environ.get("EMP_CONFIG_PATH")
    if override:
        return Path(override)

    here = Path(__file__).resolve()
    repo_root = here.parents[3]  # .../backend/app/core/config.py -> repo root
    candidates = [
        Path("/config/config.env"),
        repo_root / "config" / "config.env",
        Path.cwd() / "config" / "config.env",
        Path.cwd().parent / "config" / "config.env",
        repo_root / "config" / "config-temp.env",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return candidates[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    app_name: str = "Enterprise Metadata Platform"
    app_env: Literal["development", "test", "production"] = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    secret_key: str = Field(
        default="change-me-to-a-long-random-secret-key-for-jwt-signing-32chars",
        min_length=32,
    )
    encryption_key: str = Field(
        default="0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    )
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:4200,http://localhost:8080,http://localhost"

    database_url: str = Field(
        default="postgresql+psycopg://metadata:metadata_secret@localhost:5433/metadata_catalog"
    )
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/1"

    default_profile_sample_size: int = 10_000
    max_profile_sample_size: int = 50_000
    export_dir: str = "./exports"
    export_ttl_hours: int = 24

    seed_admin_email: str = "admin@example.com"
    seed_admin_password: str = "Admin123!"
    seed_admin_name: str = "Platform Administrator"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        json_path = resolve_config_path()
        sources: list[PydanticBaseSettingsSource] = [init_settings, env_settings]
        if json_path.is_file():
            sources.append(JsonConfigSettingsSource(settings_cls, json_file=json_path))
        sources.append(file_secret_settings)
        return tuple(sources)

    @field_validator("encryption_key")
    @classmethod
    def validate_encryption_key(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 32:
            raise ValueError("ENCRYPTION_KEY must be at least 32 characters")
        return cleaned

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
