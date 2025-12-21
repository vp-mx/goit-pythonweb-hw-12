"""Integration tests for authentication routes."""

import pytest
from unittest.mock import patch, AsyncMock
from src.auth.jwt import create_email_verification_token


@pytest.fixture
def mock_send_email():
    """Mock the send_verification_email function."""
    with patch("src.routes.auth.send_verification_email", new_callable=AsyncMock) as mock:
        yield mock


def test_register_new_user(client, mock_send_email, db_session):
    """Test registering a new user."""
    response = client.post(
        "/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "securepassword123"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "newuser@example.com"
    assert data["is_verified"] is False
    assert "id" in data
    assert "hashed_password" not in data  # Should not expose password
    # Verify email was sent
    mock_send_email.assert_called_once()


def test_register_duplicate_email(client, test_user, mock_send_email):
    """Test that registering with existing email returns 409."""
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",  # Already exists
            "password": "somepassword"
        }
    )

    assert response.status_code == 409
    assert "already exists" in response.json()["detail"].lower()


def test_register_invalid_email(client, mock_send_email):
    """Test registration with invalid email format."""
    response = client.post(
        "/auth/register",
        json={
            "email": "notanemail",
            "password": "password123"
        }
    )

    assert response.status_code == 422  # Validation error


def test_register_short_password(client, mock_send_email):
    """Test registration with password too short."""
    response = client.post(
        "/auth/register",
        json={
            "email": "user@example.com",
            "password": "short"  # Less than 8 characters
        }
    )

    assert response.status_code == 422  # Validation error


def test_login_success(client, test_user):
    """Test successful login."""
    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",  # OAuth2 uses 'username' field
            "password": "testpassword"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client, test_user):
    """Test login with incorrect password."""
    response = client.post(
        "/auth/login",
        data={
            "username": "test@example.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


def test_login_nonexistent_user(client, db_session):
    """Test login with nonexistent user."""
    response = client.post(
        "/auth/login",
        data={
            "username": "nonexistent@example.com",
            "password": "somepassword"
        }
    )

    assert response.status_code == 401


def test_get_me_authenticated(client, test_user, auth_headers):
    """Test getting current user profile with valid token."""
    response = client.get("/auth/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == test_user.email
    assert data["id"] == test_user.id
    assert data["is_verified"] is True


def test_get_me_unauthenticated(client):
    """Test getting current user without token."""
    response = client.get("/auth/me")

    assert response.status_code == 401


def test_get_me_invalid_token(client):
    """Test getting current user with invalid token."""
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid_token"}
    )

    assert response.status_code == 401


def test_verify_email_success(client, db_session, mock_send_email):
    """Test email verification with valid token."""
    # Create unverified user via API
    client.post(
        "/auth/register",
        json={
            "email": "unverified@example.com",
            "password": "password123"
        }
    )

    # Generate verification token
    token = create_email_verification_token("unverified@example.com")

    # Verify email
    response = client.get(f"/auth/verify-email?token={token}")

    assert response.status_code == 200
    assert "successfully verified" in response.json()["message"].lower()


def test_verify_email_invalid_token(client):
    """Test email verification with invalid token."""
    response = client.get("/auth/verify-email?token=invalid_token")

    assert response.status_code == 400
    assert "invalid" in response.json()["detail"].lower()


def test_verify_email_already_verified(client, test_user):
    """Test verifying email that's already verified."""
    token = create_email_verification_token(test_user.email)

    response = client.get(f"/auth/verify-email?token={token}")

    assert response.status_code == 200
    assert "already verified" in response.json()["message"].lower()


def test_verify_email_nonexistent_user(client, db_session):
    """Test verifying email for user that doesn't exist."""
    token = create_email_verification_token("nonexistent@example.com")

    response = client.get(f"/auth/verify-email?token={token}")

    assert response.status_code == 404


@patch("src.routes.auth.upload_avatar")
def test_update_avatar_success(mock_upload, client, test_user, auth_headers):
    """Test updating user avatar."""
    mock_upload.return_value = "https://cloudinary.com/avatar.jpg"

    # Create a mock file
    files = {
        "file": ("avatar.jpg", b"fake image content", "image/jpeg")
    }

    response = client.patch(
        "/auth/avatar",
        headers=auth_headers,
        files=files
    )

    assert response.status_code == 200
    data = response.json()
    assert data["avatar_url"] == "https://cloudinary.com/avatar.jpg"


def test_update_avatar_unauthenticated(client):
    """Test updating avatar without authentication."""
    files = {
        "file": ("avatar.jpg", b"fake image content", "image/jpeg")
    }

    response = client.patch("/auth/avatar", files=files)

    assert response.status_code == 401


def test_update_avatar_invalid_file_type(client, auth_headers):
    """Test updating avatar with non-image file."""
    files = {
        "file": ("document.pdf", b"fake pdf content", "application/pdf")
    }

    response = client.patch(
        "/auth/avatar",
        headers=auth_headers,
        files=files
    )

    assert response.status_code == 400
    assert "image" in response.json()["detail"].lower()
