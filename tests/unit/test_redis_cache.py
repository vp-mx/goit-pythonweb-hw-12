"""Unit tests for Redis cache service."""

import pytest
from unittest.mock import MagicMock, patch
import json

from src.services.redis_cache import RedisCache
from src.models import User, UserRole


@pytest.fixture
def mock_redis():
    """Mock Redis client."""
    with patch("src.services.redis_cache.redis.Redis") as mock:
        redis_instance = MagicMock()
        mock.return_value = redis_instance
        yield redis_instance


@pytest.fixture
def redis_cache_service(mock_redis):
    """Create RedisCache instance with mocked Redis."""
    return RedisCache()


@pytest.fixture
def sample_user():
    """Create a sample user for testing."""
    user = User(
        id=1,
        email="test@example.com",
        hashed_password="hashed_password",
        is_verified=True,
        role=UserRole.USER,
        avatar_url="https://example.com/avatar.jpg"
    )
    return user


def test_set_user(redis_cache_service, mock_redis, sample_user):
    """Test setting user in cache."""
    redis_cache_service.set_user(sample_user.email, sample_user)

    # Verify setex was called with correct parameters
    mock_redis.setex.assert_called_once()
    call_args = mock_redis.setex.call_args

    # Check cache key
    assert call_args[0][0] == f"user:{sample_user.email}"

    # Check expiration time (default 15 minutes = 900 seconds)
    assert call_args[0][1] == 900

    # Check cached data
    cached_data = json.loads(call_args[0][2])
    assert cached_data["id"] == sample_user.id
    assert cached_data["email"] == sample_user.email
    assert cached_data["role"] == "user"
    assert cached_data["is_verified"] is True
    assert cached_data["avatar_url"] == sample_user.avatar_url


def test_set_user_custom_expiration(redis_cache_service, mock_redis, sample_user):
    """Test setting user in cache with custom expiration time."""
    custom_expiry = 3600  # 1 hour

    redis_cache_service.set_user(sample_user.email, sample_user, expire_time=custom_expiry)

    call_args = mock_redis.setex.call_args
    assert call_args[0][1] == custom_expiry


def test_get_user_found(redis_cache_service, mock_redis, sample_user):
    """Test getting user from cache when user exists."""
    # Setup mock to return cached user data
    cached_data = {
        "id": sample_user.id,
        "email": sample_user.email,
        "hashed_password": sample_user.hashed_password,
        "is_verified": sample_user.is_verified,
        "role": sample_user.role.value,
        "avatar_url": sample_user.avatar_url
    }
    mock_redis.get.return_value = json.dumps(cached_data)

    # Get user from cache
    result = redis_cache_service.get_user(sample_user.email)

    # Verify get was called with correct key
    mock_redis.get.assert_called_once_with(f"user:{sample_user.email}")

    # Verify returned data
    assert result is not None
    assert result["id"] == sample_user.id
    assert result["email"] == sample_user.email
    assert result["role"] == "user"


def test_get_user_not_found(redis_cache_service, mock_redis):
    """Test getting user from cache when user doesn't exist."""
    mock_redis.get.return_value = None

    result = redis_cache_service.get_user("nonexistent@example.com")

    assert result is None
    mock_redis.get.assert_called_once()


def test_delete_user(redis_cache_service, mock_redis):
    """Test deleting user from cache."""
    email = "test@example.com"

    redis_cache_service.delete_user(email)

    # Verify delete was called with correct key
    mock_redis.delete.assert_called_once_with(f"user:{email}")


def test_clear_all_users(redis_cache_service, mock_redis):
    """Test clearing all user cache entries."""
    # Setup mock to return some cache keys
    mock_keys = [f"user:user{i}@example.com" for i in range(5)]
    mock_redis.scan_iter.return_value = iter(mock_keys)

    redis_cache_service.clear_all_users()

    # Verify scan_iter was called with correct pattern
    mock_redis.scan_iter.assert_called_once_with("user:*")

    # Verify delete was called for each key
    assert mock_redis.delete.call_count == len(mock_keys)
    for key in mock_keys:
        mock_redis.delete.assert_any_call(key)


def test_set_user_with_admin_role(redis_cache_service, mock_redis):
    """Test caching admin user."""
    admin_user = User(
        id=2,
        email="admin@example.com",
        hashed_password="hashed_password",
        is_verified=True,
        role=UserRole.ADMIN,
        avatar_url=None
    )

    redis_cache_service.set_user(admin_user.email, admin_user)

    call_args = mock_redis.setex.call_args
    cached_data = json.loads(call_args[0][2])

    assert cached_data["role"] == "admin"
    assert cached_data["avatar_url"] is None
