import uuid
from datetime import datetime, timedelta, timezone

import jwt

from reconx.config.settings import settings

ALGORITHM = "HS256"


def create_access_token(user_id: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode = {
        "sub": str(user_id),
        "role": role,
        "iat": datetime.now(timezone.utc),
        "exp": expire,
        "jti": str(uuid.uuid4()),
    }
    encoded_jwt = jwt.encode(to_encode, settings.security.jwt_secret, algorithm=ALGORITHM)
    return encoded_jwt


def create_refresh_token(user_id: str) -> dict:
    expire = datetime.now(timezone.utc) + timedelta(days=7)
    token_id = str(uuid.uuid4())
    to_encode = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": datetime.now(timezone.utc),
        "exp": expire,
        "jti": token_id,
    }
    encoded_jwt = jwt.encode(to_encode, settings.security.jwt_secret, algorithm=ALGORITHM)
    return {"token": encoded_jwt, "jti": token_id, "exp": expire}


_REVOKED_TOKENS: set[str] = set()


def revoke_token(token_or_jti: str) -> None:
    """Add token string or jti to blacklist."""
    _REVOKED_TOKENS.add(token_or_jti)


def is_token_blacklisted(token_or_jti: str) -> bool:
    """Check if token or jti is in blacklist."""
    return token_or_jti in _REVOKED_TOKENS


def verify_token(token: str) -> dict:
    if is_token_blacklisted(token):
        raise ValueError("Token has been revoked")
    try:
        payload = jwt.decode(token, settings.security.jwt_secret, algorithms=[ALGORITHM])
        jti = payload.get("jti")
        if jti and is_token_blacklisted(jti):
            raise ValueError("Token has been revoked")
        return payload
    except jwt.ExpiredSignatureError as e:
        raise ValueError("Token is expired") from e
    except jwt.InvalidTokenError as e:
        raise ValueError("Invalid token") from e
