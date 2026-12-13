from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.auth import LoginAttempt, User

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AuthStatusResponse(BaseModel):
    authenticated: bool
    email: str | None = None


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def get_current_user_email(
    access_token: str | None = Cookie(default=None),
) -> str:
    """Dependency that requires a valid access_token cookie."""
    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    email = decode_token(access_token, expected_type="access")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return email


async def get_current_user(
    email: str = Depends(get_current_user_email),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Return the authenticated User row, creating it if bootstrapped via env."""
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if not user:
        user = User(
            email=email,
            password_hash=settings.admin_password_hash or hash_password("bootstrap"),
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    return user


@router.post("/signup", response_model=AuthStatusResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    payload: SignupRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthStatusResponse:
    """Register a new user account and set httpOnly JWT cookies."""
    existing = (
        await db.execute(select(User).where(User.email == payload.email))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(email=payload.email, password_hash=hash_password(payload.password))
    db.add(user)
    await db.commit()

    access_token = create_access_token(subject=payload.email)
    refresh_token = create_refresh_token(subject=payload.email)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthStatusResponse(authenticated=True, email=payload.email)


@router.post("/login", response_model=AuthStatusResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> AuthStatusResponse:
    """Authenticate single-user admin and set httpOnly JWT cookies."""
    client_ip = _get_client_ip(request)
    now = datetime.now(UTC)

    attempt_result = await db.execute(
        select(LoginAttempt).where(LoginAttempt.ip_address == client_ip)
    )
    attempt = attempt_result.scalar_one_or_none()

    if attempt and attempt.locked_until:
        locked_until = (
            attempt.locked_until.replace(tzinfo=UTC)
            if attempt.locked_until.tzinfo is None
            else attempt.locked_until
        )
        if locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed login attempts. Try again later.",
            )

    # Check DB user first, then fall back to env-configured admin
    user_result = await db.execute(select(User).where(User.email == payload.email))
    user = user_result.scalar_one_or_none()

    valid = False
    if user:
        valid = verify_password(payload.password, user.password_hash)
    elif payload.email == settings.admin_email and settings.admin_password_hash:
        valid = verify_password(payload.password, settings.admin_password_hash)

    if not valid:
        if not attempt:
            attempt = LoginAttempt(ip_address=client_ip, failed_count=1)
            db.add(attempt)
        else:
            attempt.failed_count += 1
            if attempt.failed_count >= settings.login_max_attempts:
                attempt.locked_until = now + timedelta(minutes=settings.login_lockout_minutes)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # Reset failed attempts on success
    if attempt:
        attempt.failed_count = 0
        attempt.locked_until = None
        await db.commit()

    access_token = create_access_token(subject=payload.email)
    refresh_token = create_refresh_token(subject=payload.email)
    _set_auth_cookies(response, access_token, refresh_token)

    return AuthStatusResponse(authenticated=True, email=payload.email)


@router.post("/refresh", response_model=AuthStatusResponse)
async def refresh(
    response: Response,
    refresh_token: str | None = Cookie(default=None),
) -> AuthStatusResponse:
    """Rotate access and refresh tokens using the refresh_token cookie."""
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )
    email = decode_token(refresh_token, expected_type="refresh")
    if not email:
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    new_access = create_access_token(subject=email)
    new_refresh = create_refresh_token(subject=email)
    _set_auth_cookies(response, new_access, new_refresh)

    return AuthStatusResponse(authenticated=True, email=email)


@router.post("/logout", response_model=AuthStatusResponse)
async def logout(response: Response) -> AuthStatusResponse:
    """Clear auth cookies."""
    _clear_auth_cookies(response)
    return AuthStatusResponse(authenticated=False, email=None)


@router.get("/me", response_model=AuthStatusResponse)
async def me(email: str = Depends(get_current_user_email)) -> AuthStatusResponse:
    """Return current authenticated user."""
    return AuthStatusResponse(authenticated=True, email=email)
