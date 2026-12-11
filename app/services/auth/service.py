import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictError
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.services.auth.models import User
from app.services.auth.schemas import TokenResponse, UserRegister

# Used to keep login timing similar whether or not the e-mail exists.
_DUMMY_HASH = hash_password("timing-attack-protection-1")


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def register_user(db: AsyncSession, data: UserRegister, *, is_admin: bool = False) -> User:
    if await get_by_email(db, data.email):
        raise ConflictError("Email already registered")

    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        is_admin=is_admin,
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:  # concurrent registration with the same e-mail
        raise ConflictError("Email already registered") from None
    await db.refresh(user)
    return user


async def authenticate(db: AsyncSession, email: str, password: str) -> User | None:
    user = await get_by_email(db, email)
    if user is None:
        verify_password(password, _DUMMY_HASH)
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


async def get_active_user(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    user = await db.get(User, user_id)
    return user if user and user.is_active else None


def issue_tokens(user: User) -> TokenResponse:
    subject = str(user.id)
    return TokenResponse(
        access_token=create_access_token(subject),
        refresh_token=create_refresh_token(subject),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
