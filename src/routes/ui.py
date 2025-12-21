"""UI routes for web interface."""

from fastapi import APIRouter, Depends, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from typing import Optional
from src.auth.jwt import verify_token

from src.connection import get_db
from src.repositories.users import UserRepository
from src.repositories.contacts import ContactRepository
from src.auth.password import verify_password
from src.models import UserRole
from src.auth.jwt import (
    create_access_token,
    create_password_reset_token,
    verify_password_reset_token
)
from src.services.email import send_password_reset_email
from src.services.cloudinary import upload_avatar


router = APIRouter(prefix="/ui", tags=["UI"])
templates = Jinja2Templates(directory="templates")


# Cookie-based authentication helper
def get_current_user_from_cookie(
    request: Request,
    db: Session = Depends(get_db)
) -> Optional[dict]:
    """Get current user from session cookie."""
    token = request.cookies.get("access_token")
    if not token:
        return None

    email = verify_token(token)
    if not email:
        return None

    repo = UserRepository(db)
    user = repo.get_by_email(email)
    return user


@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Redirect to login or contacts."""
    return RedirectResponse(url="/ui/login")


@router.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    message: Optional[str] = None
):
    """Display login page."""
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "message": message}
    )


@router.post("/login")
async def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Process login form."""
    repo = UserRepository(db)
    user = repo.get_by_email(email)

    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Invalid email or password"
            },
            status_code=400
        )

    # Create access token
    access_token = create_access_token(data={"sub": user.email})

    # Redirect to contacts page
    response = RedirectResponse(url="/ui/contacts", status_code=303)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        max_age=1800,  # 30 minutes
        samesite="lax"
    )
    return response


@router.get("/logout")
async def logout():
    """Logout user."""
    response = RedirectResponse(url="/ui/login?message=Logged out successfully", status_code=303)
    response.delete_cookie("access_token")
    return response


@router.get("/contacts", response_class=HTMLResponse)
async def contacts_page(
    request: Request,
    db: Session = Depends(get_db)
):
    """Display contacts page."""
    user = get_current_user_from_cookie(request, db)
    if not user:
        return RedirectResponse(url="/ui/login", status_code=303)

    # Get user's contacts
    contact_repo = ContactRepository(db)
    contacts = contact_repo.get_all(user)

    return templates.TemplateResponse(
        "contacts.html",
        {
            "request": request,
            "user": user,
            "contacts": contacts
        }
    )


@router.get("/current-user", response_class=HTMLResponse)
async def profile_page(
    request: Request,
    message: Optional[str] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Display user profile page."""
    user = get_current_user_from_cookie(request, db)
    if not user:
        return RedirectResponse(url="/ui/login", status_code=303)

    return templates.TemplateResponse(
        "profile.html",
        {
            "request": request,
            "user": user,
            "message": message,
            "error": error
        }
    )


@router.post("/update-avatar")
async def update_avatar_ui(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Update user avatar (Admin only)."""
    user = get_current_user_from_cookie(request, db)
    if not user:
        return RedirectResponse(url="/ui/login", status_code=303)

    # Check if user is admin
    if user.role != UserRole.ADMIN:
        return RedirectResponse(
            url="/ui/current-user?error=Admin access required to update avatar",
            status_code=303
        )

    # Validate file type
    if not file.content_type.startswith("image/"):
        return RedirectResponse(
            url="/ui/current-user?error=File must be an image",
            status_code=303
        )

    try:
        # Upload to Cloudinary
        avatar_url = await upload_avatar(file, user.id)

        # Update user avatar URL in database
        repo = UserRepository(db)
        repo.update_avatar(user, avatar_url)

        return RedirectResponse(
            url="/ui/current-user?message=Avatar updated successfully",
            status_code=303
        )
    except Exception as e:
        return RedirectResponse(
            url=f"/ui/current-user?error={str(e)}",
            status_code=303
        )


@router.post("/change-password")
async def change_password_ui(
    request: Request,
    current_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Change user password."""
    user = get_current_user_from_cookie(request, db)
    if not user:
        return RedirectResponse(url="/ui/login", status_code=303)

    # Verify current password
    if not verify_password(current_password, user.hashed_password):
        return RedirectResponse(
            url="/ui/current-user?error=Current password is incorrect",
            status_code=303
        )

    # Verify passwords match
    if new_password != confirm_password:
        return RedirectResponse(
            url="/ui/current-user?error=New passwords do not match",
            status_code=303
        )

    # Verify password length
    if len(new_password) < 8:
        return RedirectResponse(
            url="/ui/current-user?error=Password must be at least 8 characters",
            status_code=303
        )

    # Update password
    repo = UserRepository(db)
    repo.reset_password(user, new_password)

    return RedirectResponse(
        url="/ui/current-user?message=Password changed successfully",
        status_code=303
    )


@router.get("/request-reset", response_class=HTMLResponse)
async def request_reset_page(
    request: Request,
    message: Optional[str] = None
):
    """Display password reset request page."""
    return templates.TemplateResponse(
        "request_reset.html",
        {"request": request, "message": message}
    )


@router.post("/request-reset")
async def request_reset_ui(
    request: Request,
    email: str = Form(...),
    db: Session = Depends(get_db)
):
    """Request password reset."""
    repo = UserRepository(db)
    user = repo.get_by_email(email)

    # Always return success to prevent email enumeration
    if user:
        reset_token = create_password_reset_token(user.email)
        await send_password_reset_email(user.email, reset_token)

    return RedirectResponse(
        url="/ui/request-reset?message=If the email exists, a password reset link has been sent",
        status_code=303
    )


@router.get("/reset-password", response_class=HTMLResponse)
async def reset_password_page(
    request: Request,
    token: str,
    error: Optional[str] = None
):
    """Display password reset page."""
    # Verify token is valid
    email = verify_password_reset_token(token)
    if not email:
        return RedirectResponse(
            url="/ui/login?error=Invalid or expired reset token",
            status_code=303
        )

    return templates.TemplateResponse(
        "reset_password.html",
        {
            "request": request,
            "token": token,
            "error": error
        }
    )


@router.post("/reset-password")
async def reset_password_ui(
    request: Request,
    token: str,
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Reset password with token."""
    # Verify token
    email = verify_password_reset_token(token)
    if not email:
        return RedirectResponse(
            url="/ui/login?error=Invalid or expired reset token",
            status_code=303
        )

    # Verify passwords match
    if password != confirm_password:
        return RedirectResponse(
            url=f"/ui/reset-password?token={token}&error=Passwords do not match",
            status_code=303
        )

    # Get user
    repo = UserRepository(db)
    user = repo.get_by_email(email)

    if not user:
        return RedirectResponse(
            url="/ui/login?error=User not found",
            status_code=303
        )

    # Reset password
    repo.reset_password(user, password)

    return RedirectResponse(
        url="/ui/login?message=Password reset successfully. Please login.",
        status_code=303
    )
