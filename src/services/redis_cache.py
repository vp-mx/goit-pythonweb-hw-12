"""Redis caching service for user data."""

import json
import redis
from typing import Optional

from src.settings import settings
from src.models import User


class RedisCache:
    """Redis cache service for storing user data."""

    def __init__(self):
        """Initialize Redis connection."""
        self.redis_client = redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=0,
            decode_responses=True
        )

    def get_user(self, email: str) -> Optional[dict]:
        """
        Retrieve user data from cache.

        Args:
            email: User email address

        Returns:
            User data dictionary or None if not found
        """
        cache_key = f"user:{email}"
        cached_data = self.redis_client.get(cache_key)

        if cached_data:
            return json.loads(cached_data)
        return None

    def set_user(self, email: str, user: User, expire_time: int = 900) -> None:
        """
        Store user data in cache.

        Args:
            email: User email address
            user: User model instance
            expire_time: Cache expiration time in seconds (default 15 minutes)
        """
        cache_key = f"user:{email}"
        user_data = {
            "id": user.id,
            "email": user.email,
            "hashed_password": user.hashed_password,
            "is_verified": user.is_verified,
            "role": user.role.value,
            "avatar_url": user.avatar_url,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
        }
        self.redis_client.setex(
            cache_key,
            expire_time,
            json.dumps(user_data)
        )

    def delete_user(self, email: str) -> None:
        """
        Remove user data from cache.

        Args:
            email: User email address
        """
        cache_key = f"user:{email}"
        self.redis_client.delete(cache_key)

    def clear_all_users(self) -> None:
        """Clear all user cache entries."""
        for key in self.redis_client.scan_iter("user:*"):
            self.redis_client.delete(key)


# Global cache instance
redis_cache = RedisCache()