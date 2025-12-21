"""Password hashing and verification utilities using Argon2."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

ph = PasswordHasher()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hashed password.

    :param plain_password: The plain text password to verify.
    :param hashed_password: The hashed password to verify against.
    :return: True if the password matches, False otherwise.
    """
    try:
        ph.verify(hashed_password, plain_password)
        return True
    except VerifyMismatchError:
        return False


def hash_password(password: str) -> str:
    """Hash a password using Argon2.

    :param password: The plain text password to hash.
    :return: The hashed password.
    """
    return ph.hash(password)