"""Integration tests for contact routes."""

from datetime import date, timedelta
from src.models import Contact, User
from src.auth.jwt import create_access_token
from src.repositories.contacts import ContactRepository
from src.repositories.users import UserRepository


def test_create_contact_success(client, db_session, test_user, auth_headers):
    """Test creating a new contact."""
    response = client.post(
        "/contacts/",
        headers=auth_headers,
        json={
            "first_name": "Alice",
            "last_name": "Johnson",
            "email": "alice@example.com",
            "phone": "+1234567890",
            "birthday": "1990-05-15"
        }
    )

    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "Alice"
    assert data["last_name"] == "Johnson"
    assert data["email"] == "alice@example.com"
    assert "id" in data


def test_create_contact_unauthenticated(client):
    """Test creating contact without authentication."""
    response = client.post(
        "/contacts/",
        json={
            "first_name": "Bob",
            "last_name": "Smith",
            "email": "bob@example.com",
            "phone": "+0987654321",
            "birthday": "1992-03-20"
        }
    )

    assert response.status_code == 401


def test_create_contact_unverified_user(client, db_session):
    """Test that unverified user cannot create contacts."""

    # Create unverified user
    repo = UserRepository(db_session)
    unverified_user = repo.create(email="unverified@example.com", password="password")

    # Create token for unverified user
    token = create_access_token({"sub": unverified_user.email})
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/contacts/",
        headers=headers,
        json={
            "first_name": "Test",
            "last_name": "User",
            "email": "test@example.com",
            "phone": "+1111111111",
            "birthday": "1990-01-01"
        }
    )

    assert response.status_code == 403


def test_create_contact_invalid_data(client, auth_headers):
    """Test creating contact with invalid data."""
    response = client.post(
        "/contacts/",
        headers=auth_headers,
        json={
            "first_name": "A",  # Too short (min 3)
            "last_name": "B",   # Too short
            "email": "invalid-email",
            "phone": "+1234567890",
            "birthday": "1990-01-01"
        }
    )

    assert response.status_code == 422


def test_get_all_contacts(client, test_user, test_contact, auth_headers):
    """Test getting all contacts for user."""
    response = client.get("/contacts/", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 1
    assert data[0]["email"] == test_contact.email


def test_get_all_contacts_pagination(client, db_session, test_user, auth_headers):
    """Test pagination for get all contacts."""
    # Create multiple contacts via API
    for i in range(5):
        client.post(
            "/contacts/",
            headers=auth_headers,
            json={
                "first_name": f"User{i}",
                "last_name": f"Test{i}",
                "email": f"user{i}@example.com",
                "phone": f"+123456789{i}",
                "birthday": "1990-01-01"
            }
        )

    # Test limit
    response = client.get("/contacts/?limit=3", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) == 3

    # Test skip
    response = client.get("/contacts/?skip=3&limit=10", headers=auth_headers)
    assert response.status_code == 200
    assert len(response.json()) >= 2


def test_get_all_contacts_user_isolation(client, test_user, test_contact, auth_headers):
    """Test that users only see their own contacts."""
    # Get contacts for user
    response = client.get("/contacts/", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    # Should only see own contact
    assert len(data) >= 1
    assert all(c["email"] != "other_contact@example.com" for c in data)


def test_get_contact_by_id(client, test_contact, auth_headers):
    """Test getting a specific contact by ID."""
    response = client.get(f"/contacts/{test_contact.id}", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_contact.id
    assert data["email"] == test_contact.email


def test_get_contact_not_found(client, auth_headers):
    """Test getting nonexistent contact."""
    response = client.get("/contacts/99999", headers=auth_headers)

    assert response.status_code == 404


def test_get_contact_other_user(client, db_session, test_user, auth_headers):
    """Test that user cannot access another user's contact."""

    # Create another user with a contact
    other_user = User(
        email="other@example.com",
        hashed_password="hash",
        is_verified=True
    )
    db_session.add(other_user)
    db_session.commit()

    other_contact = Contact(
        first_name="Other",
        last_name="Contact",
        email="other@example.com",
        phone="+1111111111",
        birthday=date(1990, 1, 1),
        user_id=other_user.id
    )
    db_session.add(other_contact)
    db_session.commit()

    # Try to access other user's contact
    response = client.get(f"/contacts/{other_contact.id}", headers=auth_headers)

    assert response.status_code == 404


def test_search_contacts(client, db_session, test_user, auth_headers):
    """Test searching contacts."""
    # Create contacts via API
    client.post(
        "/contacts/",
        headers=auth_headers,
        json={
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice@example.com",
            "phone": "+1111111111",
            "birthday": "1990-01-01"
        }
    )
    client.post(
        "/contacts/",
        headers=auth_headers,
        json={
            "first_name": "Bob",
            "last_name": "Johnson",
            "email": "bob@example.com",
            "phone": "+2222222222",
            "birthday": "1991-02-02"
        }
    )

    response = client.get("/contacts/search/?query=alice", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["first_name"] == "Alice"


def test_search_contacts_not_found(client, auth_headers):
    """Test searching with no results."""
    response = client.get("/contacts/search/?query=nonexistent", headers=auth_headers)

    assert response.status_code == 404


def test_search_contacts_short_query(client, auth_headers):
    """Test search with query too short."""
    response = client.get("/contacts/search/?query=ab", headers=auth_headers)

    assert response.status_code == 422  # Validation error (min_length=3)


def test_get_upcoming_birthdays(client, db_session, test_user, auth_headers):
    """Test getting contacts with upcoming birthdays."""
    today = date.today()
    tomorrow = today + timedelta(days=1)

    # Create contact with birthday tomorrow via API
    client.post(
        "/contacts/",
        headers=auth_headers,
        json={
            "first_name": "Birthday",
            "last_name": "Person",
            "email": "birthday@example.com",
            "phone": "+1111111111",
            "birthday": f"1990-{tomorrow.month:02d}-{tomorrow.day:02d}"
        }
    )

    response = client.get("/contacts/birthdays/", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    emails = [c["email"] for c in data]
    assert "birthday@example.com" in emails


def test_update_contact(client, db_session, test_contact, auth_headers):
    """Test updating a contact."""
    response = client.put(
        f"/contacts/{test_contact.id}",
        headers=auth_headers,
        json={
            "first_name": "Updated",
            "email": "updated@example.com"
        }
    )

    assert response.status_code == 200
    data = response.json()
    assert data["first_name"] == "Updated"
    assert data["email"] == "updated@example.com"


def test_update_contact_not_found(client, auth_headers):
    """Test updating nonexistent contact."""
    response = client.put(
        "/contacts/99999",
        headers=auth_headers,
        json={"first_name": "Updated"}
    )

    assert response.status_code == 404


def test_update_contact_other_user(client, db_session, test_user, auth_headers):
    """Test that user cannot update another user's contact."""

    other_user = User(
        email="other@example.com",
        hashed_password="hash",
        is_verified=True
    )
    db_session.add(other_user)
    db_session.commit()

    other_contact = Contact(
        first_name="Other",
        last_name="Contact",
        email="other@example.com",
        phone="+1111111111",
        birthday=date(1990, 1, 1),
        user_id=other_user.id
    )
    db_session.add(other_contact)
    db_session.commit()

    response = client.put(
        f"/contacts/{other_contact.id}",
        headers=auth_headers,
        json={"first_name": "Hacked"}
    )

    assert response.status_code == 404


def test_delete_contact(client, test_contact, auth_headers, db_session):
    """Test deleting a contact."""
    response = client.delete(f"/contacts/{test_contact.id}", headers=auth_headers)

    assert response.status_code == 204

    # Verify contact is deleted
    user_repo = UserRepository(db_session)
    user = user_repo.get_by_email("test@example.com")
    contact_repo = ContactRepository(db_session)
    deleted = contact_repo.get_by_id(test_contact.id, user)

    assert deleted is None


def test_delete_contact_not_found(client, auth_headers):
    """Test deleting nonexistent contact."""
    response = client.delete("/contacts/99999", headers=auth_headers)

    assert response.status_code == 404


def test_delete_contact_other_user(client, db_session, test_user, auth_headers):
    """Test that user cannot delete another user's contact."""
    other_user = User(
        email="other@example.com",
        hashed_password="hash",
        is_verified=True
    )
    db_session.add(other_user)
    db_session.commit()

    other_contact = Contact(
        first_name="Other",
        last_name="Contact",
        email="other@example.com",
        phone="+1111111111",
        birthday=date(1990, 1, 1),
        user_id=other_user.id
    )
    db_session.add(other_contact)
    db_session.commit()

    response = client.delete(f"/contacts/{other_contact.id}", headers=auth_headers)

    assert response.status_code == 404

    contact_repo = ContactRepository(db_session)
    contact = contact_repo.get_by_id(other_contact.id, other_user)
    assert contact is not None
