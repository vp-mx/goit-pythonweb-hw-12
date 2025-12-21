"""FastAPI dependencies for authentication."""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from src.connection import get_db
from src.auth.jwt import verify_token
from src.models import User, UserRole
from src.services.redis_cache import redis_cache

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    Uses Redis cache to avoid database queries for frequently accessed users.

    :param token: JWT token from Authorization header
    :param db: Database session
    :return: Current user
    :raises HTTPException: 401 if credentials are invalid
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    email = verify_token(token)
    if email is None:
        raise credentials_exception

    # Try to get user from cache first
    cached_user_data = redis_cache.get_user(email)

    if cached_user_data:
        # Reconstruct User object from cached data
        from datetime import datetime
        user = User(
            id=cached_user_data["id"],
            email=cached_user_data["email"],
            hashed_password=cached_user_data["hashed_password"],
            is_verified=cached_user_data["is_verified"],
            role=UserRole(cached_user_data["role"]),
            avatar_url=cached_user_data["avatar_url"],
            created_at=datetime.fromisoformat(cached_user_data["created_at"]) if cached_user_data.get("created_at") else None,
            updated_at=datetime.fromisoformat(cached_user_data["updated_at"]) if cached_user_data.get("updated_at") else None,
        )
        return user

    # If not in cache, query database
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception

    # Store in cache for future requests
    redis_cache.set_user(email, user)

    return user


async def get_verified_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency to ensure the current user has verified their email.

    :param current_user: Current authenticated user
    :return: Verified user
    :raises HTTPException: 403 if email is not verified
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified. Please verify your email address."
        )
    return current_user


async def get_admin_user(
    current_user: User = Depends(get_verified_user)
) -> User:
    """
    Dependency to ensure the current user is an admin.

    :param current_user: Current verified user
    :return: Admin user
    :raises HTTPException: 403 if user is not an admin
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required. You do not have permission to perform this action."
        )
    return current_user