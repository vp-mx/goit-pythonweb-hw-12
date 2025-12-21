"""Unit tests for ContactRepository."""

import pytest
from datetime import date, timedelta
from src.repositories.contacts import ContactRepository
from src.schemas import ContactBase, ContactUpdate
from src.models import Contact, User
from src.auth.password import hash_password


@pytest.fixture
def other_user(db_session):
    """Create another test user."""
    user = User(
        email="other@example.com",
        hashed_password=hash_password("password"),
        is_verified=True
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_get_all_returns_user_contacts_only(db_session, test_user, other_user):
    """Test that get_all returns only contacts belonging to the user."""
    # Create contacts for both users
    contact1 = Contact(
        first_name="John",
        last_name="Doe",
        email="john@example.com",
        phone="+1234567890",
        birthday=date(1990, 1, 1),
        user_id=test_user.id
    )
    contact2 = Contact(
        first_name="Jane",
        last_name="Smith",
        email="jane@example.com",
        phone="+0987654321",
        birthday=date(1992, 2, 2),
        user_id=other_user.id
    )
    db_session.add_all([contact1, contact2])
    db_session.commit()

    repo = ContactRepository(db_session)
    contacts = repo.get_all(test_user)

    assert len(contacts) == 1
    assert contacts[0].email == "john@example.com"
    assert contacts[0].user_id == test_user.id


def test_get_all_with_pagination(db_session, test_user):
    """Test pagination in get_all."""
    # Create multiple contacts
    for i in range(5):
        contact = Contact(
            first_name=f"User{i}",
            last_name=f"Test{i}",
            email=f"user{i}@example.com",
            phone=f"+123456789{i}",
            birthday=date(1990, 1, 1),
            user_id=test_user.id
        )
        db_session.add(contact)
    db_session.commit()

    repo = ContactRepository(db_session)

    # Test limit
    contacts = repo.get_all(test_user, skip=0, limit=3)
    assert len(contacts) == 3

    # Test skip
    contacts = repo.get_all(test_user, skip=2, limit=10)
    assert len(contacts) == 3


def test_get_by_id_returns_contact(db_session, test_user, test_contact):
    """Test getting contact by ID."""
    repo = ContactRepository(db_session)
    contact = repo.get_by_id(test_contact.id, test_user)

    assert contact is not None
    assert contact.id == test_contact.id
    assert contact.email == test_contact.email


def test_get_by_id_returns_none_for_other_user(db_session, test_user, test_contact, other_user):
    """Test that get_by_id returns None for contacts not belonging to user."""
    repo = ContactRepository(db_session)
    contact = repo.get_by_id(test_contact.id, other_user)

    assert contact is None


def test_search_by_first_name(db_session, test_user):
    """Test searching contacts by first name."""
    contacts = [
        Contact(
            first_name="Alice",
            last_name="Johnson",
            email="alice@example.com",
            phone="+1111111111",
            birthday=date(1990, 1, 1),
            user_id=test_user.id
        ),
        Contact(
            first_name="Bob",
            last_name="Smith",
            email="bob@example.com",
            phone="+2222222222",
            birthday=date(1991, 2, 2),
            user_id=test_user.id
        ),
    ]
    db_session.add_all(contacts)
    db_session.commit()

    repo = ContactRepository(db_session)
    results = repo.search("ali", test_user)

    assert len(results) == 1
    assert results[0].first_name == "Alice"


def test_search_by_last_name(db_session, test_user):
    """Test searching contacts by last name."""
    contact = Contact(
        first_name="Charlie",
        last_name="Brown",
        email="charlie@example.com",
        phone="+3333333333",
        birthday=date(1992, 3, 3),
        user_id=test_user.id
    )
    db_session.add(contact)
    db_session.commit()

    repo = ContactRepository(db_session)
    results = repo.search("bro", test_user)

    assert len(results) == 1
    assert results[0].last_name == "Brown"


def test_search_by_email(db_session, test_user):
    """Test searching contacts by email."""
    contact = Contact(
        first_name="David",
        last_name="Wilson",
        email="david.wilson@example.com",
        phone="+4444444444",
        birthday=date(1993, 4, 4),
        user_id=test_user.id
    )
    db_session.add(contact)
    db_session.commit()

    repo = ContactRepository(db_session)
    results = repo.search("david.wilson", test_user)

    assert len(results) == 1
    assert results[0].email == "david.wilson@example.com"


def test_search_case_insensitive(db_session, test_user):
    """Test that search is case-insensitive."""
    contact = Contact(
        first_name="Emma",
        last_name="Davis",
        email="emma@example.com",
        phone="+5555555555",
        birthday=date(1994, 5, 5),
        user_id=test_user.id
    )
    db_session.add(contact)
    db_session.commit()

    repo = ContactRepository(db_session)
    results = repo.search("EMMA", test_user)

    assert len(results) == 1
    assert results[0].first_name == "Emma"


def test_get_upcoming_birthdays(db_session, test_user):
    """Test getting contacts with upcoming birthdays."""
    today = date.today()
    tomorrow = today + timedelta(days=1)
    week_later = today + timedelta(days=6)
    two_weeks_later = today + timedelta(days=14)

    contacts = [
        Contact(
            first_name="Birthday",
            last_name="Tomorrow",
            email="tomorrow@example.com",
            phone="+1111111111",
            birthday=date(1990, tomorrow.month, tomorrow.day),
            user_id=test_user.id
        ),
        Contact(
            first_name="Birthday",
            last_name="NextWeek",
            email="nextweek@example.com",
            phone="+2222222222",
            birthday=date(1991, week_later.month, week_later.day),
            user_id=test_user.id
        ),
        Contact(
            first_name="Birthday",
            last_name="TwoWeeks",
            email="twoweeks@example.com",
            phone="+3333333333",
            birthday=date(1992, two_weeks_later.month, two_weeks_later.day),
            user_id=test_user.id
        ),
    ]
    db_session.add_all(contacts)
    db_session.commit()

    repo = ContactRepository(db_session)
    results = repo.get_upcoming_birthdays(test_user, days=7)

    # Should include tomorrow and next week, but not two weeks
    assert len(results) == 2
    emails = {contact.email for contact in results}
    assert "tomorrow@example.com" in emails
    assert "nextweek@example.com" in emails
    assert "twoweeks@example.com" not in emails


def test_create_contact(db_session, test_user):
    """Test creating a new contact."""
    contact_data = ContactBase(
        first_name="New",
        last_name="Contact",
        email="new@example.com",
        phone="+9999999999",
        birthday=date(1995, 6, 6)
    )

    repo = ContactRepository(db_session)
    contact = repo.create(contact_data, test_user)

    assert contact.id is not None
    assert contact.first_name == "New"
    assert contact.last_name == "Contact"
    assert contact.email == "new@example.com"
    assert contact.user_id == test_user.id


def test_update_contact(db_session, test_user, test_contact):
    """Test updating a contact."""
    update_data = ContactUpdate(
        first_name="Updated",
        email="updated@example.com"
    )

    repo = ContactRepository(db_session)
    updated = repo.update(test_contact.id, update_data, test_user)

    assert updated is not None
    assert updated.first_name == "Updated"
    assert updated.email == "updated@example.com"
    # Last name should remain unchanged
    assert updated.last_name == test_contact.last_name


def test_update_nonexistent_contact(db_session, test_user):
    """Test updating a contact that doesn't exist."""
    update_data = ContactUpdate(first_name="Updated")

    repo = ContactRepository(db_session)
    result = repo.update(99999, update_data, test_user)

    assert result is None


def test_delete_contact(db_session, test_user, test_contact):
    """Test deleting a contact."""
    repo = ContactRepository(db_session)
    success = repo.delete(test_contact.id, test_user)

    assert success is True
    # Verify contact is deleted
    deleted = repo.get_by_id(test_contact.id, test_user)
    assert deleted is None


def test_delete_nonexistent_contact(db_session, test_user):
    """Test deleting a contact that doesn't exist."""
    repo = ContactRepository(db_session)
    success = repo.delete(99999, test_user)

    assert success is False


def test_delete_other_user_contact(db_session, test_user, test_contact, other_user):
    """Test that user cannot delete another user's contact."""
    repo = ContactRepository(db_session)
    success = repo.delete(test_contact.id, other_user)

    assert success is False
    # Verify contact still exists for original user
    contact = repo.get_by_id(test_contact.id, test_user)
    assert contact is not None
