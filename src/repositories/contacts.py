"""Repository for Contact database operations."""

from datetime import date, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import or_, extract, and_

from src.models import Contact, User
from src.schemas import ContactBase, ContactUpdate


class ContactRepository:
    """Repository for Contact CRUD operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_all(self, user: User, skip: int = 0, limit: int = 100) -> List[Contact]:
        """Get all contacts for a specific user with pagination."""
        return (
            self.db.query(Contact)
            .filter(Contact.user_id == user.id)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_by_id(self, contact_id: int, user: User) -> Optional[Contact]:
        """Get a contact by ID for a specific user."""
        return (
            self.db.query(Contact)
            .filter(Contact.id == contact_id, Contact.user_id == user.id)
            .first()
        )

    def search(
        self, query: str, user: User, skip: int = 0, limit: int = 100
    ) -> List[Contact]:
        """Search contacts by name or email for a specific user."""
        search_pattern = f"%{query}%"
        return (
            self.db.query(Contact)
            .filter(
                Contact.user_id == user.id,
                or_(
                    Contact.first_name.ilike(search_pattern),
                    Contact.last_name.ilike(search_pattern),
                    Contact.email.ilike(search_pattern)
                )
            )
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_upcoming_birthdays(self, user: User, days: int = 7) -> List[Contact]:
        """Get contacts with birthdays in the next N days for a specific user."""
        today = date.today()
        upcoming_contacts = []

        for i in range(days + 1):
            target_date = today + timedelta(days=i)
            contacts = (
                self.db.query(Contact)
                .filter(
                    Contact.user_id == user.id,
                    extract('month', Contact.birthday) == target_date.month,
                    extract('day', Contact.birthday) == target_date.day
                )
                .all()
            )
            upcoming_contacts.extend(contacts)

        return upcoming_contacts

    def create(self, contact_data: ContactBase, user: User) -> Contact:
        """Create a new contact for a specific user."""
        contact = Contact(**contact_data.model_dump(), user_id=user.id)
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)
        return contact

    def update(
        self, contact_id: int, contact_data: ContactUpdate, user: User
    ) -> Optional[Contact]:
        """Update a contact for a specific user."""
        contact = self.get_by_id(contact_id, user)
        if not contact:
            return None

        update_data = contact_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(contact, field, value)

        self.db.commit()
        self.db.refresh(contact)
        return contact

    def delete(self, contact_id: int, user: User) -> bool:
        """Delete a contact for a specific user."""
        contact = self.get_by_id(contact_id, user)
        if not contact:
            return False

        self.db.delete(contact)
        self.db.commit()
        return True