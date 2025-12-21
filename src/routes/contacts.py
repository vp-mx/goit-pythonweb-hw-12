"""Contact management routes."""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from src.connection import get_db
from src.models import User
from src.schemas import ContactResponse, ContactBase, ContactUpdate
from src.repositories.contacts import ContactRepository
from src.auth.dependencies import get_verified_user

router = APIRouter(prefix="/contacts", tags=["Contacts"])


@router.post(
    "/",
    response_model=ContactResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new contact"
)
async def create_contact(
    contact: ContactBase,
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """
    Create a new contact for the current user.

    :raises HTTPException: 409 if contact with this email already exists
    """
    repo = ContactRepository(db)
    try:
        return repo.create(contact, current_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Contact with this email already exists"
        )


@router.get(
    "/",
    response_model=List[ContactResponse],
    summary="Get all contacts"
)
async def get_contacts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Get all contacts for the current user with pagination."""
    repo = ContactRepository(db)
    return repo.get_all(current_user, skip, limit)


@router.get(
    "/search/",
    response_model=List[ContactResponse],
    summary="Search contacts"
)
async def search_contacts(
    query: str = Query(..., min_length=3),
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Search contacts by name or email for the current user."""
    repo = ContactRepository(db)
    contacts = repo.search(query, current_user)

    if not contacts:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No contacts found matching '{query}'"
        )

    return contacts


@router.get(
    "/birthdays/",
    response_model=List[ContactResponse],
    summary="Get upcoming birthdays"
)
async def get_birthdays(
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Get contacts with birthdays in the next 7 days for the current user."""
    repo = ContactRepository(db)
    return repo.get_upcoming_birthdays(current_user)


@router.get(
    "/{contact_id}",
    response_model=ContactResponse,
    summary="Get contact by ID"
)
async def get_contact(
    contact_id: int,
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Get a specific contact by ID for the current user."""
    repo = ContactRepository(db)
    contact = repo.get_by_id(contact_id, current_user)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contact with ID {contact_id} not found"
        )

    return contact


@router.put(
    "/{contact_id}",
    response_model=ContactResponse,
    summary="Update contact"
)
async def update_contact(
    contact_id: int,
    contact: ContactUpdate,
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Update a contact for the current user."""
    repo = ContactRepository(db)
    updated_contact = repo.update(contact_id, contact, current_user)

    if not updated_contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contact with ID {contact_id} not found"
        )

    return updated_contact


@router.delete(
    "/{contact_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete contact"
)
async def delete_contact(
    contact_id: int,
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db)
):
    """Delete a contact for the current user."""
    repo = ContactRepository(db)
    success = repo.delete(contact_id, current_user)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Contact with ID {contact_id} not found"
        )

    return None