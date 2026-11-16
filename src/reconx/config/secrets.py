from reconx.core.errors import ConfigurationError

WEAK_SECRETS = {
    "password123",
    "secret",
    "admin",
    "reconx",
    "changeme",
    "test",
    "c4f8a9e2d1b74a3f8c5e6d0a7b9c2e1f4a8b0c3d5e7f9a1b3c5d7e9f1a3b5c7d",
    "production_random_secret_at_least_32_characters_long",
    "insecure-default",
    "default",
}


def validate_secrets(settings_obj):
    raw_secret = getattr(getattr(settings_obj, "security", None), "jwt_secret", None) or getattr(settings_obj, "jwt_secret", "")
    secret = str(raw_secret).strip()

    if not secret:
        raise ConfigurationError("JWT_SECRET must be configured and non-empty.")

    if len(secret) < 32:
        raise ConfigurationError(f"JWT_SECRET must be at least 32 characters long (found {len(secret)}).")

    secret_lower = secret.lower()
    for weak in WEAK_SECRETS:
        if weak == secret_lower or secret_lower.startswith(weak):
            raise ConfigurationError(f"JWT_SECRET contains forbidden weak phrase: '{weak}'")

