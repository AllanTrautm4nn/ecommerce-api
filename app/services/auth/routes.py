import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import rate_limit
from app.core.config import settings
from app.core.deps import CurrentUser, DbSession
from app.core.security import decode_token
from app.services.auth import service
from app.services.auth.schemas import RefreshRequest, TokenResponse, UserLogin, UserRegister, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])

_INVALID_CREDENTIALS = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(data: UserRegister, db: DbSession) -> UserResponse:
    """Create a new customer account."""
    user = await service.register_user(db, data)
    return UserResponse.model_validate(user)


async def _login(db: AsyncSession, request: Request, email: str, password: str) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:login:{client_ip}:{email}"
    await rate_limit.hit(key, settings.LOGIN_RATE_LIMIT_ATTEMPTS, settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS)

    user = await service.authenticate(db, email, password)
    if user is None:
        raise _INVALID_CREDENTIALS
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user")

    await rate_limit.reset(key)
    return service.issue_tokens(user)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, request: Request, db: DbSession) -> TokenResponse:
    """Exchange e-mail and password (JSON body) for an access token and a refresh token."""
    return await _login(db, request, data.email, data.password)


@router.post("/token", response_model=TokenResponse, summary="Login (form, used by Authorize)")
async def login_form(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], request: Request, db: DbSession
) -> TokenResponse:
    """OAuth2 password flow (form data), used by the **Authorize** button in Swagger.

    Put the e-mail in the `username` field.
    """
    try:
        credentials = UserLogin(email=form.username, password=form.password)
    except ValidationError:
        raise _INVALID_CREDENTIALS from None
    return await _login(db, request, credentials.email, credentials.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, db: DbSession) -> TokenResponse:
    """Issue a new token pair from a valid refresh token."""
    payload = decode_token(data.refresh_token, expected_type="refresh")
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    try:
        user_id = uuid.UUID(payload["sub"])
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token") from None

    user = await service.get_active_user(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
    return service.issue_tokens(user)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> UserResponse:
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(user)
