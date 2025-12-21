from pydantic import BaseModel, Field, EmailStr
from datetime import date, datetime
from typing import Optional

from src.models import UserRole


class ContactBase(BaseModel):
    """Base schema for a contact in the address book."""

    first_name: str = Field(min_length=3, max_length=50)
    last_name: str = Field(min_length=3, max_length=50)
    email: EmailStr
    phone: str
    birthday: date
    additional_data: Optional[str] = None


class ContactUpdate(BaseModel):
    """Schema for updating an existing contact. All fields are optional."""

    first_name: Optional[str] = Field(None, min_length=3, max_length=50)
    last_name: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birthday: Optional[date] = None
    additional_data: Optional[str] = None


class ContactResponse(ContactBase):
    """Schema for returning contact data in responses."""

    id: int

    class Config:
        from_attributes = True


class UserBase(BaseModel):
    """Base schema for user."""
    email: EmailStr


class UserCreate(UserBase):
    """Schema for user registration."""
    password: str = Field(min_length=8, max_length=100)


class UserResponse(UserBase):
    """Schema for user response."""
    id: int
    is_verified: bool
    role: UserRole
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    """Schema for JWT token response."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Schema for token payload data."""
    email: Optional[str] = None


class PasswordResetRequest(BaseModel):
    """Schema for requesting password reset."""
    email: EmailStr


class PasswordReset(BaseModel):
    """Schema for resetting password with token."""
    token: str
    new_password: str = Field(min_length=8, max_length=100)