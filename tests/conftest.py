"""Pytest configuration and fixtures."""

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from src.auth.jwt import create_access_token
from src.models import Base, User, Contact
from src.main import app
from src.connection import get_db

# Use in-memory SQLite with shared cache for tests
SQLALCHEMY_DATABASE_URL = "sqlite:///file:testdb?mode=memory&cache=shared&uri=true"


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh database session for each test."""
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False, "uri": True}
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    from src.auth.password import hash_password
    from src.models import UserRole

    user = User(
        email="test@example.com",
        hashed_password=hash_password("testpassword"),
        is_verified=True,
        role=UserRole.USER
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def admin_user(db_session):
    """Create an admin user."""
    from src.auth.password import hash_password
    from src.models import UserRole

    user = User(
        email="admin@example.com",
        hashed_password=hash_password("adminpassword"),
        is_verified=True,
        role=UserRole.ADMIN
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture
def test_contact(db_session, test_user):
    """Create a test contact."""
    from datetime import date

    contact = Contact(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        phone="+1234567890",
        birthday=date(1990, 1, 1),
        user_id=test_user.id
    )
    db_session.add(contact)
    db_session.commit()
    db_session.refresh(contact)
    return contact


@pytest.fixture
def client(db_session):
    """Create FastAPI test client with overridden database."""
    def override_get_db():
        try:
            yield db_session
        except Exception:
            db_session.rollback()
            raise

    app.dependency_overrides[get_db] = override_get_db

    yield TestClient(app)

    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client, test_user):
    """Get authentication headers for test user."""

    token = create_access_token({"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers(client, admin_user):
    """Get authentication headers for admin user."""

    token = create_access_token({"sub": admin_user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def mock_redis():
    """Mock Redis for all tests to avoid connection issues."""
    from unittest.mock import MagicMock, patch

    with patch("src.services.redis_cache.redis.Redis") as mock:
        redis_instance = MagicMock()
        # Default behavior: cache miss (returns None)
        redis_instance.get.return_value = None
        mock.return_value = redis_instance
        yield redis_instance
