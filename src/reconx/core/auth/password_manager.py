import re

import bcrypt


def hash_password(password: str) -> str:
    """Hash password using direct bcrypt."""
    validate_password_strength(password)
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password against bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def validate_password_strength(password: str):
    if len(password) < 12:
        raise ValueError("Password must be at least 12 characters long.")

    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must contain at least one uppercase letter.")

    if not re.search(r"[a-z]", password):
        raise ValueError("Password must contain at least one lowercase letter.")

    if not re.search(r"\d", password):
        raise ValueError("Password must contain at least one number.")

    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        raise ValueError("Password must contain at least one special character.")

    weak_passwords = {
        "password1234",
        "password12345",
        "administrator",
        "reconxpassword123",
        "p@ssword1234",
        "changeme1234",
        "letmein123456",
        "qwerty123456",
        "adminadmin123",
        "welcome123456",
    }
    if password.lower() in weak_passwords:
        raise ValueError("Password is too weak.")
