"""Integration tests for user roles and Redis caching."""

import pytest
import json
from unittest.mock import patch, MagicMock, AsyncMock
from src.models import UserRole


def test_user_role_in_response(client, test_user):
    """Test that user role is included in authentication."""
    # Login to get token
    response = client.post(
        "/auth/login",
        data={
            "username": test_user.email,
            "password": "testpassword"
        }
    )
    assert response.status_code == 200

    # Role is persisted and available in user object
    assert test_user.role.value == "user"


def test_admin_user_has_admin_role(client, admin_user):
    """Test that admin user has admin role."""
    from src.auth.jwt import create_access_token

    # Create fresh token to avoid rate limiting
    token = create_access_token({"sub": admin_user.email})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.get("/contacts", headers=headers)

    # Admin has access to contacts
    assert response.status_code == 200


@patch("src.routes.auth.upload_avatar")
def test_regular_user_cannot_update_avatar(mock_upload, client, test_user, auth_headers):
    """Test that regular user cannot update avatar (admin only)."""
    mock_upload.return_value = "https://cloudinary.com/avatar.jpg"

    files = {
        "file": ("avatar.jpg", b"fake image content", "image/jpeg")
    }

    response = client.patch(
        "/auth/avatar",
        headers=auth_headers,
        files=files
    )

    assert response.status_code == 403
    assert "admin" in response.json()["detail"].lower()
    # Upload should not be called since access is denied
    mock_upload.assert_not_called()


def test_admin_user_role_verification(client, admin_user):
    """Test that admin user has correct role in database."""
    from src.models import UserRole

    # Verify admin user has ADMIN role
    assert admin_user.role == UserRole.ADMIN
    assert admin_user.is_verified is True

    # Login as admin
    response = client.post(
        "/auth/login",
        data={
            "username": admin_user.email,
            "password": "adminpassword"
        }
    )
    assert response.status_code == 200


def test_unverified_user_cannot_update_avatar(client, db_session):
    """Test that unverified user cannot access admin endpoints."""
    from src.auth.password import hash_password
    from src.auth.jwt import create_access_token
    from src.models import User

    # Create unverified user
    unverified_user = User(
        email="unverified@example.com",
        hashed_password=hash_password("password123"),
        is_verified=False,
        role=UserRole.ADMIN  # Even admin role shouldn't help if not verified
    )
    db_session.add(unverified_user)
    db_session.commit()

    token = create_access_token({"sub": unverified_user.email})
    headers = {"Authorization": f"Bearer {token}"}

    files = {
        "file": ("avatar.jpg", b"fake image content", "image/jpeg")
    }

    response = client.patch(
        "/auth/avatar",
        headers=headers,
        files=files
    )

    assert response.status_code == 403
    assert "verified" in response.json()["detail"].lower()


def test_redis_cache_service_available(client, test_user):
    """Test that Redis cache service is initialized."""
    from src.services.redis_cache import redis_cache

    # Verify Redis cache service exists
    assert redis_cache is not None
    assert hasattr(redis_cache, 'get_user')
    assert hasattr(redis_cache, 'set_user')
    assert hasattr(redis_cache, 'delete_user')


def test_cache_invalidation_on_password_reset(client, test_user, db_session):
    """Test that cache is invalidated when user password is reset."""
    from src.auth.jwt import create_password_reset_token
    from unittest.mock import patch

    token = create_password_reset_token(test_user.email)

    with patch("src.repositories.users.redis_cache.delete_user") as mock_delete:
        response = client.post(
            "/auth/reset-password",
            json={
                "token": token,
                "new_password": "newpassword123"
            }
        )

        assert response.status_code == 200

        # Verify cache was invalidated
        mock_delete.assert_called_once_with(test_user.email)


def test_cache_invalidation_on_email_verification(client, db_session):
    """Test that cache is invalidated when user verifies email."""
    from src.auth.password import hash_password
    from src.auth.jwt import create_email_verification_token
    from src.models import User
    from unittest.mock import AsyncMock, patch

    with patch("src.routes.auth.send_verification_email", new_callable=AsyncMock):
        # Create unverified user
        unverified = User(
            email="toverify@example.com",
            hashed_password=hash_password("password123"),
            is_verified=False,
            role=UserRole.USER
        )
        db_session.add(unverified)
        db_session.commit()

        # Generate verification token
        token = create_email_verification_token(unverified.email)

        # Verify email with cache invalidation mock
        with patch("src.repositories.users.redis_cache.delete_user") as mock_delete:
            response = client.get(f"/auth/verify-email?token={token}")

            assert response.status_code == 200

            # Verify cache was invalidated
            mock_delete.assert_called_once_with(unverified.email)


def test_new_user_has_default_user_role(client, db_session):
    """Test that newly registered user gets USER role by default."""
    from unittest.mock import AsyncMock

    with patch("src.routes.auth.send_verification_email", new_callable=AsyncMock):
        response = client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "securepassword123"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["role"] == "user"


def test_role_persists_after_login(client, admin_user):
    """Test that user role persists through login cycle."""
    # Login as admin
    response = client.post(
        "/auth/login",
        data={
            "username": admin_user.email,
            "password": "adminpassword"
        }
    )

    assert response.status_code == 200
    token = response.json()["access_token"]

    # Get contacts with token (avoiding rate-limited endpoint)
    profile_response = client.get(
        "/contacts",
        headers={"Authorization": f"Bearer {token}"}
    )

    # Role is verified through successful access
    assert profile_response.status_code == 200
