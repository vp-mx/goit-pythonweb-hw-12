"""JWT token generation and validation utilities."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import jwt, JWTError

from src.settings import settings


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token.

    :param data: Data to encode in the token (typically {"sub": user_email})
    :param expires_delta: Optional custom expiration time
    :return: Encoded JWT token
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """Verify a JWT token and extract the email.

    :param token: JWT token to verify
    :return: Email from token if valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            return None
        return email
    except Exception:
        return None


def create_email_verification_token(email: str) -> str:
    """Create a JWT token for email verification.

    :param email: User email to encode in token
    :return: Encoded JWT token
    """
    expires_delta = timedelta(hours=settings.verification_token_expire_hours)
    return create_access_token({"sub": email, "type": "email_verification"}, expires_delta)


def verify_email_token(token: str) -> Optional[str]:
    """Verify an email verification token.

    :param token: Email verification token
    :return: Email if token is valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        if payload.get("type") != "email_verification":
            return None
        email: str = payload.get("sub")
        return email
    except JWTError:
        return None


def create_password_reset_token(email: str) -> str:
    """Create a JWT token for password reset.

    :param email: User email to encode in token
    :return: Encoded JWT token
    """
    expires_delta = timedelta(hours=1)  # Password reset tokens expire in 1 hour
    return create_access_token({"sub": email, "type": "password_reset"}, expires_delta)


def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify a password reset token.

    :param token: Password reset token
    :return: Email if token is valid, None otherwise
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        if payload.get("type") != "password_reset":
            return None
        email: str = payload.get("sub")
        return email
    except JWTError:
        return None