import os
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select

from reconx.config.settings import settings
from reconx.core.auth.jwt_manager import verify_token
from reconx.core.auth.permissions import Permission, Role, has_permission
from reconx.core.database.models import User
from reconx.core.database.repositories.user import user_repo
from reconx.core.database.session import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if token:
        try:
            payload = verify_token(token)
            user_id = payload.get("sub")
            if not isinstance(user_id, str):
                raise credentials_exception
            user = await user_repo.get(db, id=user_id)
            if user is None:
                raise credentials_exception
            if not user.is_active:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User account is deactivated",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return user
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e),
                headers={"WWW-Authenticate": "Bearer"},
            ) from e

    # Security Hardening: Enforce valid credentials by default; require explicit opt-in for dev auto-login
    allow_dev_auto_login = (
        getattr(getattr(settings, "security", None), "allow_dev_auto_login", False)
        or os.getenv("RECONX_DEV_AUTO_LOGIN", "").lower() in ("true", "1")
    )
    if not allow_dev_auto_login:
        raise credentials_exception

    # In development/testing/personal usage only when token is omitted and dev auto-login is explicitly enabled:
    dev_user = await user_repo.get(db, id="dev-operator")
    if dev_user is None:
        dev_user = await db.scalar(select(User).where(User.username == "analyst_test"))
    if dev_user is None:
        dev_user = User(
            id="dev-operator",
            username="operator",
            email="operator@horizon.internal",
            password_hash="dev-only-hash",
            role="admin",
            is_active=True,
        )
    else:
        dev_user.role = "admin"
    return dev_user


def require_permission(permission: Permission):
    async def permission_checker(current_user: User = Depends(get_current_user)):
        role = getattr(current_user, "role", None)
        if not has_permission(role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission {permission.value} required",
            )
        return current_user

    return permission_checker


async def require_admin(current_user: User = Depends(get_current_user)):
    role = getattr(current_user, "role", None)
    if role != "admin" and role != Role.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user


async def require_operator(current_user: User = Depends(get_current_user)):
    role = getattr(current_user, "role", None)
    if role not in {"admin", "operator", Role.ADMIN, Role.OPERATOR}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operator access required",
        )
    return current_user
