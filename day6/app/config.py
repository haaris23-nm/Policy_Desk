"""Twelve-factor configuration loaded from environment variables with fail-early checks."""

import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass

DEV_ONLY_SECRET = "dev-only-secret-change-me-before-production"


@dataclass(frozen=True)
class Settings:
    """Application settings with safe development defaults."""

    env: str = "dev"
    secret_key: str = DEV_ONLY_SECRET
    database_path: str = "var/policydesk.db"
    llm_provider: str = "offline"
    llm_api_key: str = ""
    llm_model: str = "gemini-3.5-flash-lite"
    llm_api_url: str = ""
    embedding_provider: str = "offline"
    embedding_model: str = "gemini-embedding-2"
    price_input_per_million: float = 0.3
    price_output_per_million: float = 2.5
    monthly_token_budget: int = 2_000_000
    rate_limit_per_minute: int = 30
    login_limit_per_minute: int = 10
    session_minutes: int = 30
    max_question_chars: int = 500
    max_body_bytes: int = 64_000
    cache_ttl_seconds: int = 300
    metrics_token: str = ""
    offline_delay_ms: int = 0

    @property
    def is_prod(self) -> bool:
        return self.env.lower() in {"prod", "production"}


def _read(source: Mapping[str, str], key: str, default: str) -> str:
    value = source.get(key)
    return default if value is None or value == "" else value.strip()


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Read settings from the environment and fail early on invalid configuration."""
    source = os.environ if env is None else env
    app_env = _read(source, "APP_ENV", "dev").lower()
    raw_secret = (source.get("SECRET_KEY") or "").strip()
    is_prod = app_env in {"prod", "production"}
    # In non-production dev/test runs, invent a fresh random secret when none is supplied.
    secret = raw_secret if (is_prod or raw_secret) else secrets.token_urlsafe(32)

    settings = Settings(
        env=app_env,
        secret_key=secret,
        database_path=_read(source, "DATABASE_PATH", "var/policydesk.db"),
        llm_provider=_read(source, "LLM_PROVIDER", "offline").lower(),
        llm_api_key=(source.get("LLM_API_KEY") or "").strip(),
        llm_model=_read(source, "LLM_MODEL", "gemini-3.5-flash-lite"),
        llm_api_url=(source.get("LLM_API_URL") or "").strip(),
        embedding_provider=_read(source, "EMBEDDING_PROVIDER", "offline").lower(),
        embedding_model=_read(source, "EMBEDDING_MODEL", "gemini-embedding-2"),
        price_input_per_million=float(_read(source, "PRICE_INPUT_PER_MILLION", "0.3")),
        price_output_per_million=float(
            _read(source, "PRICE_OUTPUT_PER_MILLION", "2.5")
        ),
        monthly_token_budget=int(_read(source, "MONTHLY_TOKEN_BUDGET", "2000000")),
        rate_limit_per_minute=int(_read(source, "RATE_LIMIT_PER_MINUTE", "30")),
        login_limit_per_minute=int(_read(source, "LOGIN_LIMIT_PER_MINUTE", "10")),
        session_minutes=int(_read(source, "SESSION_MINUTES", "30")),
        max_question_chars=int(_read(source, "MAX_QUESTION_CHARS", "500")),
        max_body_bytes=int(_read(source, "MAX_BODY_BYTES", "64000")),
        cache_ttl_seconds=int(_read(source, "CACHE_TTL_SECONDS", "300")),
        metrics_token=(source.get("METRICS_TOKEN") or "").strip(),
        offline_delay_ms=int(_read(source, "OFFLINE_DELAY_MS", "0")),
    )

    if settings.is_prod and (
        len(settings.secret_key) < 32 or settings.secret_key == DEV_ONLY_SECRET
    ):
        raise RuntimeError("SECRET_KEY must be at least 32 characters in production.")
    if settings.llm_provider != "offline" and not settings.llm_api_key:
        raise RuntimeError("LLM_API_KEY is required when LLM_PROVIDER is not offline.")
    if settings.llm_provider == "openai" and not settings.llm_api_url:
        raise RuntimeError("LLM_API_URL is required when LLM_PROVIDER is openai.")
    if settings.embedding_provider != "offline" and not settings.llm_api_key:
        raise RuntimeError(
            "LLM_API_KEY is required when EMBEDDING_PROVIDER is not offline."
        )
    return settings
