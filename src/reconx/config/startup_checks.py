import os

from reconx.config.secrets import validate_secrets
from reconx.config.settings import settings
from reconx.core.exceptions.errors import ConfigurationError


def run_startup_checks():
    if not settings.database.url:
        raise ConfigurationError("DATABASE_URL must be configured.")

    if settings.app.env == "production":
        env_secret = os.getenv("JWT_SECRET") or os.getenv("HORIZON_JWT_SECRET")
        if not env_secret:
            raise ConfigurationError(
                "JWT_SECRET is absent or empty. Production deployment strictly requires an "
                "explicitly supplied, high-entropy JWT_SECRET environment variable."
            )

    validate_secrets(settings)

    valid_envs = {"development", "testing", "staging", "production"}
    if settings.app.env not in valid_envs:
        raise ConfigurationError(f"APP_ENV invalid. Allowed: {valid_envs}")

    if settings.logging.level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
        raise ConfigurationError("LOG_LEVEL must be a valid logging level.")

