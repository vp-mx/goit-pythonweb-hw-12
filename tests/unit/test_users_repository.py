"""Unit tests for UserRepository."""

from src.repositories.users import UserRepository
from src.auth.password import verify_password


def test_get_by_email_returns_user(db_session, test_user):
    """Test getting user by email."""
    repo = UserRepository(db_session)
    user = repo.get_by_email("test@example.com")

    assert user is not None
    assert user.id == test_user.id
    assert user.email == "test@example.com"


def test_get_by_email_returns_none_for_nonexistent(db_session):
    """Test that get_by_email returns None for nonexistent user."""
    repo = UserRepository(db_session)
    user = repo.get_by_email("nonexistent@example.com")

    assert user is None


def test_get_by_id_returns_user(db_session, test_user):
    """Test getting user by ID."""
    repo = UserRepository(db_session)
    user = repo.get_by_id(test_user.id)

    assert user is not None
    assert user.id == test_user.id
    assert user.email == test_user.email


def test_get_by_id_returns_none_for_nonexistent(db_session):
    """Test that get_by_id returns None for nonexistent user."""
    repo = UserRepository(db_session)
    user = repo.get_by_id(99999)

    assert user is None


def test_create_user(db_session):
    """Test creating a new user."""
    repo = UserRepository(db_session)
    user = repo.create(email="newuser@example.com", password="mypassword123")

    assert user.id is not None
    assert user.email == "newuser@example.com"
    assert user.is_verified is False
    assert user.hashed_password != "mypassword123"  # Should be hashed
    # Verify password is correctly hashed
    assert verify_password("mypassword123", user.hashed_password) is True


def test_create_user_hashes_password(db_session):
    """Test that create method hashes the password."""
    repo = UserRepository(db_session)
    user = repo.create(email="secure@example.com", password="plaintext")

    # Password should be hashed, not stored as plaintext
    assert user.hashed_password != "plaintext"
    assert len(user.hashed_password) > 20  # Hashed passwords are long
    # Verify the hash works
    assert verify_password("plaintext", user.hashed_password) is True
    assert verify_password("wrongpassword", user.hashed_password) is False


def test_verify_email(db_session):
    """Test verifying user's email."""
    repo = UserRepository(db_session)
    user = repo.create(email="unverified@example.com", password="password")

    assert user.is_verified is False

    verified_user = repo.verify_email(user)

    assert verified_user.is_verified is True
    assert verified_user.id == user.id


def test_verify_email_persists(db_session):
    """Test that email verification persists in database."""
    repo = UserRepository(db_session)
    user = repo.create(email="persist@example.com", password="password")

    repo.verify_email(user)

    # Fetch user again from database
    fetched_user = repo.get_by_email("persist@example.com")
    assert fetched_user.is_verified is True


def test_update_avatar(db_session, test_user):
    """Test updating user's avatar URL."""
    repo = UserRepository(db_session)
    avatar_url = "https://example.com/avatar.jpg"

    updated_user = repo.update_avatar(test_user, avatar_url)

    assert updated_user.avatar_url == avatar_url
    assert updated_user.id == test_user.id


def test_update_avatar_persists(db_session, test_user):
    """Test that avatar update persists in database."""
    repo = UserRepository(db_session)
    avatar_url = "https://cloudinary.com/my-avatar.png"

    repo.update_avatar(test_user, avatar_url)

    # Fetch user again from database
    fetched_user = repo.get_by_id(test_user.id)
    assert fetched_user.avatar_url == avatar_url


def test_create_user_default_values(db_session):
    """Test that newly created user has correct default values."""
    repo = UserRepository(db_session)
    user = repo.create(email="defaults@example.com", password="password")

    assert user.is_verified is False
    assert user.avatar_url is None
    assert user.created_at is not None
    assert user.updated_at is not None


def test_reset_password(db_session, test_user):
    """Test resetting user's password."""
    repo = UserRepository(db_session)
    old_password_hash = test_user.hashed_password

    updated_user = repo.reset_password(test_user, "newpassword123")

    assert updated_user.hashed_password != old_password_hash
    assert updated_user.hashed_password != "newpassword123"  # Should be hashed
    # Verify new password works
    assert verify_password("newpassword123", updated_user.hashed_password) is True
    # Verify old password doesn't work
    assert verify_password("testpassword", updated_user.hashed_password) is False


def test_reset_password_persists(db_session, test_user):
    """Test that password reset persists in database."""
    repo = UserRepository(db_session)

    repo.reset_password(test_user, "brandnewpassword")

    # Fetch user again from database
    fetched_user = repo.get_by_id(test_user.id)
    assert verify_password("brandnewpassword", fetched_user.hashed_password) is True
    assert verify_password("testpassword", fetched_user.hashed_password) is False
