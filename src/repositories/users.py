"""Repository for User database operations."""

from typing import Optional
from sqlalchemy.orm import Session

from src.models import User
from src.auth.password import hash_password
from src.services.redis_cache import redis_cache


class UserRepository:
    """Repository for User CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email address."""
        return self.db.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def create(self, email: str, password: str) -> User:
        """
        Create a new user with hashed password.

        :param email: User email
        :param password: Plain text password (will be hashed)
        :return: Created user
        """
        hashed_password = hash_password(password)
        user = User(
            email=email,
            hashed_password=hashed_password,
            is_verified=False
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def verify_email(self, user: User) -> User:
        """Mark user's email as verified."""
        user.is_verified = True
        self.db.commit()
        self.db.refresh(user)
        # Invalidate cache after updating user
        redis_cache.delete_user(user.email)
        return user

    def update_avatar(self, user: User, avatar_url: str) -> User:
        """Update user's avatar URL."""
        user.avatar_url = avatar_url
        self.db.commit()
        self.db.refresh(user)
        # Invalidate cache after updating user
        redis_cache.delete_user(user.email)
        return user

    def reset_password(self, user: User, new_password: str) -> User:
        """
        Reset user's password.

        :param user: User object
        :param new_password: New plain text password (will be hashed)
        :return: Updated user
        """
        user.hashed_password = hash_password(new_password)
        self.db.commit()
        self.db.refresh(user)
        # Invalidate cache after updating user
        redis_cache.delete_user(user.email)
        return user