"""Email service for sending verification emails."""

import logging
from fastapi import HTTPException, status
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from pydantic import EmailStr

from src.settings import settings

logger = logging.getLogger(__name__)

# Email configuration
conf = ConnectionConfig(
    MAIL_USERNAME=settings.mail_username,
    MAIL_PASSWORD=settings.mail_password,
    MAIL_FROM=settings.mail_from,
    MAIL_PORT=settings.mail_port,
    MAIL_SERVER=settings.mail_server,
    MAIL_STARTTLS=False,
    MAIL_SSL_TLS=True,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

fastmail = FastMail(conf)


async def send_verification_email(email: EmailStr, token: str):
    """
    Send email verification link to user.

    :param email: User's email address
    :param token: Verification token
    :raises HTTPException: If email sending fails
    """
    verification_url = f"{settings.base_url}/auth/verify-email?token={token}"

    html_content = f"""
    <html>
        <body>
            <h2>Welcome to ContactHub!</h2>
            <p>Please verify your email address by clicking the link below:</p>
            <p><a href="{verification_url}">Verify Email</a></p>
            <p>Or copy this link: {verification_url}</p>
            <p>This link will expire in 24 hours.</p>
            <p>If you didn't create an account, please ignore this email.</p>
        </body>
    </html>
    """

    message = MessageSchema(
        subject="Verify Your Email - ContactHub",
        recipients=[email],
        body=html_content,
        subtype="html"
    )

    try:
        await fastmail.send_message(message)
        logger.info(f"Verification email sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send verification email to {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send verification email. Please try again later."
        )


async def send_password_reset_email(email: EmailStr, token: str):
    """
    Send password reset link to user.

    :param email: User's email address
    :param token: Password reset token
    :raises HTTPException: If email sending fails
    """
    reset_url = f"{settings.base_url}/auth/reset-password?token={token}"

    html_content = f"""
    <html>
        <body>
            <h2>Password Reset Request</h2>
            <p>You requested to reset your password for ContactHub.</p>
            <p>Click the link below to reset your password:</p>
            <p><a href="{reset_url}">Reset Password</a></p>
            <p>Or copy this link: {reset_url}</p>
            <p>This link will expire in 1 hour.</p>
            <p>If you didn't request a password reset, please ignore this email.</p>
        </body>
    </html>
    """

    message = MessageSchema(
        subject="Password Reset - ContactHub",
        recipients=[email],
        body=html_content,
        subtype="html"
    )

    try:
        await fastmail.send_message(message)
        logger.info(f"Password reset email sent to {email}")
    except Exception as e:
        logger.error(f"Failed to send password reset email to {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send password reset email. Please try again later."
        )

