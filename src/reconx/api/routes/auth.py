from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user
from reconx.core.audit.audit_service import log_audit_event
from reconx.core.auth.auth_service import authenticate_user, register_user
from reconx.core.auth.jwt_manager import (
    create_access_token,
    create_refresh_token,
    revoke_token,
    verify_token,
)
from reconx.core.auth.refresh_tokens import is_token_revoked, revoke_refresh_token
from reconx.core.database.models import User
from reconx.core.database.repositories.user import user_repo
from reconx.core.database.session import get_db
from reconx.schemas.core import UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenRefreshRequest(BaseModel):
    refresh_token: str = Field(..., min_length=1, max_length=4096)


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(user_in: UserCreate, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    role = (user_in.role or "viewer").lower()
    if role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Registration as admin is forbidden. Admin role cannot be self-registered",
        )
    if role not in ("viewer", "operator"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid registration role '{role}'",
        )
    return await register_user(
        db, user_in.username, user_in.email, user_in.password, ip, role=role
    )


@router.post("/login")
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    return await authenticate_user(db, form_data.username, form_data.password, ip, user_agent)


@router.post("/refresh")
async def refresh(refresh_req: TokenRefreshRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = verify_token(refresh_req.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")

        jti = payload.get("jti")
        user_id = payload.get("sub")

        if not isinstance(jti, str) or not isinstance(user_id, str):
            raise HTTPException(status_code=401, detail="Invalid token payload")

        if await is_token_revoked(db, jti):
            raise HTTPException(status_code=401, detail="Token revoked")

        # Rotate refresh token (revoke old one, issue new one)
        await revoke_refresh_token(db, jti)
        user = await user_repo.get(db, id=user_id)
        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="Invalid user")

        access_token = create_access_token(user.id, user.role)
        new_refresh = create_refresh_token(user.id)
        return {
            "access_token": access_token,
            "refresh_token": new_refresh["token"],
            "token_type": "bearer",
        }  # nosec B105
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e)) from e


@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Blacklist current token if present in Authorization header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        revoke_token(token)

    ip = request.client.host if request.client else "unknown"
    await log_audit_event(db, action="Logout", user_id=current_user.id, ip_address=ip)
    return {"message": "Logged out successfully"}


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
