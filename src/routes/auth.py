"""Authentication routes for user registration and login."""
from fastapi import Request

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from src.connection import get_db
from src.schemas import UserCreate, UserResponse, Token, PasswordResetRequest, PasswordReset
from src.repositories.users import UserRepository
from src.auth.password import verify_password
from src.auth.jwt import (
    create_access_token,
    create_email_verification_token,
    verify_email_token,
    create_password_reset_token,
    verify_password_reset_token
)
from src.auth.dependencies import get_current_user, get_admin_user
from src.models import User
from src.services.email import send_verification_email, send_password_reset_email
from fastapi import UploadFile, File
from src.services.cloudinary import upload_avatar

router = APIRouter(prefix="/auth", tags=["Authentication"])

limiter = Limiter(key_func=get_remote_address)

# Update the /me endpoint
@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile"
)
@limiter.limit("2/minute")  # Limit to 2 requests per minute
async def get_me(
    request: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Get the current authenticated user's profile.

    Rate limit: 10 requests per minute
    Requires: Valid JWT token in Authorization header
    """
    return current_user


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user"
)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """
    Register a new user account.

    - Creates a new user with hashed password
    - Sends email verification link
    - Returns user data (without password)

    :raises HTTPException: 409 if email already exists
    """
    repo = UserRepository(db)

    # Check if user already exists
    existing_user = repo.get_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )

    try:
        user = repo.create(email=user_data.email, password=user_data.password)

        # Send verification email
        verification_token = create_email_verification_token(user.email)
        await send_verification_email(user.email, verification_token)

        return user
    except IntegrityError:

        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email already exists"
        )


@router.post(
    "/login",
    response_model=Token,
    summary="Login to get access token"
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT access token.

    - Verifies email and password
    - Returns JWT token for subsequent requests

    :raises HTTPException: 401 if credentials are invalid
    """
    repo = UserRepository(db)

    # Get user by email (username field contains email)
    user = repo.get_by_email(form_data.username)

    # Verify user exists and password is correct
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Create access token
    access_token = create_access_token(data={"sub": user.email})

    return {"access_token": access_token, "token_type": "bearer"}


@router.get(
    "/verify-email",
    summary="Verify email address"
)
async def verify_email(
    token: str,
    db: Session = Depends(get_db)
):
    """
    Verify user's email address using verification token.

    :param token: Email verification token from email link
    :raises HTTPException: 400 if token is invalid or expired
    """

    email = verify_email_token(token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification token"
        )

    repo = UserRepository(db)
    user = repo.get_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    if user.is_verified:
        return {"message": "Email already verified"}

    repo.verify_email(user)
    return {"message": "Email successfully verified"}


@router.patch(
    "/avatar",
    response_model=UserResponse,
    summary="Update user avatar (Admin only)"
)
async def update_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_admin_user),
    db: Session = Depends(get_db)
):
    """
    Upload and update user's avatar image.

    - Accepts image files (JPEG, PNG, etc.)
    - Automatically resizes to 250x250
    - Stores in Cloudinary

    Requires: Admin role and valid JWT token
    Restricted to: Admin users only
    """
    # Validate file type
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be an image"
        )

    try:
        # Upload to Cloudinary
        avatar_url = await upload_avatar(file, current_user.id)

        # Update user avatar URL in database
        repo = UserRepository(db)
        updated_user = repo.update_avatar(current_user, avatar_url)

        return updated_user

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post(
    "/request-password-reset",
    summary="Request password reset"
)
async def request_password_reset(
    reset_request: PasswordResetRequest,
    db: Session = Depends(get_db)
):
    """
    Request a password reset email.

    - Sends password reset link to user's email
    - Always returns success (even if email doesn't exist for security)
    """
    repo = UserRepository(db)
    user = repo.get_by_email(reset_request.email)

    # Always return success to prevent email enumeration
    if user:
        reset_token = create_password_reset_token(user.email)
        await send_password_reset_email(user.email, reset_token)

    return {
        "message": "If the email exists, a password reset link has been sent"
    }


@router.post(
    "/reset-password",
    summary="Reset password with token"
)
async def reset_password(
    reset_data: PasswordReset,
    db: Session = Depends(get_db)
):
    """
    Reset user password using reset token.

    :param reset_data: Token and new password
    :raises HTTPException: 400 if token is invalid
    :raises HTTPException: 404 if user not found
    """
    email = verify_password_reset_token(reset_data.token)
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )

    repo = UserRepository(db)
    user = repo.get_by_email(email)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    repo.reset_password(user, reset_data.new_password)

    return {"message": "Password successfully reset"}