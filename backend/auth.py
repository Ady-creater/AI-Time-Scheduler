"""OAuth2 and JWT authentication helpers and FastAPI dependencies."""

import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from authlib.integrations.httpx_client import AsyncOAuth2Client
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import or_
from sqlalchemy.orm import Session

import models
from config import settings
from database import get_db

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

password_hash = PasswordHash.recommended()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/users/token")


def hash_password(password: str) -> str:
    """Hash a plaintext password with Argon2."""
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    """Verify a plaintext password against a stored hash."""
    if not hashed_password:
        return False
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    if "sub" in to_encode and to_encode["sub"] is not None:
        to_encode["sub"] = str(to_encode["sub"])
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(
        to_encode,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )


def create_refresh_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT refresh token."""
    to_encode = data.copy()
    if "sub" in to_encode and to_encode["sub"] is not None:
        to_encode["sub"] = str(to_encode["sub"])
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(days=settings.refresh_token_expire_days)
    )
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(
        to_encode,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )


def _decode_token(token: str, expected_type: str | None = None) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None
    token_type = payload.get("type")
    if expected_type and token_type is not None and token_type != expected_type:
        return None
    return payload


def verify_access_token(token: str) -> str | None:
    """Verify a JWT access token and return the subject (user id) if valid."""
    payload = _decode_token(token, expected_type="access")
    return payload.get("sub") if payload else None


def verify_refresh_token(token: str) -> str | None:
    """Verify a JWT refresh token and return the subject (user id) if valid."""
    payload = _decode_token(token, expected_type="refresh")
    if not payload or payload.get("type") != "refresh":
        return None
    return payload.get("sub")


def create_oauth_state_token(provider: str = "google") -> str:
    """Create a short-lived signed JWT state token for stateless OAuth2 CSRF protection."""
    payload = {
        "sub": provider,
        "nonce": secrets.token_urlsafe(16),
        "type": "oauth_state",
        "exp": datetime.now(UTC) + timedelta(minutes=10),
    }
    return jwt.encode(
        payload,
        settings.secret_key.get_secret_value(),
        algorithm=settings.algorithm,
    )


def verify_oauth_state_token(state: str, provider: str = "google") -> bool:
    """Verify the signed OAuth2 state token."""
    payload = _decode_token(state, expected_type="oauth_state")
    return bool(
        payload
        and payload.get("type") == "oauth_state"
        and payload.get("sub") == provider
    )


def authenticate_user(
    db: Session, username_or_email: str, password: str
) -> models.User | None:
    """Authenticate a user by username or email and password."""
    user = (
        db.query(models.User)
        .filter(
            or_(
                models.User.username == username_or_email,
                models.User.email == username_or_email,
            )
        )
        .first()
    )
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> models.User:
    """Resolve and validate the current authenticated user from a Bearer JWT."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    user_id_str = verify_access_token(token)
    if not user_id_str:
        raise credentials_exception
    try:
        user_id = int(user_id_str)
    except ValueError as exc:
        raise credentials_exception from exc

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def get_google_oauth_client() -> AsyncOAuth2Client:
    """Create an Authlib AsyncOAuth2Client configured for Google OAuth2."""
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth2 is not configured on the server.",
        )
    return AsyncOAuth2Client(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        redirect_uri=settings.google_redirect_uri,
        scope="openid email profile",
    )


def _generate_unique_username(db: Session, base: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]", "", base)[:40] or "user"
    candidate = cleaned
    suffix = 1
    while db.query(models.User).filter(models.User.username == candidate).first():
        candidate = f"{cleaned[:42]}_{suffix}"
        suffix += 1
    return candidate


def get_or_create_oauth_user(
    db: Session,
    provider: str,
    sub: str,
    email: str,
    username_hint: str | None = None,
) -> models.User:
    """Find an existing OAuth user, link by email, or create a new user account."""
    user = (
        db.query(models.User)
        .filter(
            models.User.oauth_provider == provider,
            models.User.oauth_sub == sub,
        )
        .first()
    )
    if user:
        return user

    user = db.query(models.User).filter(models.User.email == email).first()
    if user:
        user.oauth_provider = provider
        user.oauth_sub = sub
        db.commit()
        db.refresh(user)
        return user

    base_name = username_hint or email.split("@", 1)[0]
    username = _generate_unique_username(db, base_name)
    user = models.User(
        username=username,
        email=email,
        password_hash=None,
        oauth_provider=provider,
        oauth_sub=sub,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
