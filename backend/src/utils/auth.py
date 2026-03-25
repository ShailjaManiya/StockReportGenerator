"""
Authentication utilities
Password hashing with salt and SHA-256
"""
import hashlib
import secrets
from typing import Tuple

from config import settings


def generate_salt() -> str:
    """Generate a random salt"""
    return secrets.token_hex(settings.SALT_LENGTH)


def hash_password(password: str, salt: str) -> str:
    """
    Hash password using SHA-256 with salt
    """
    # Combine password and salt
    salted_password = f"{password}{salt}"
    # Hash using SHA-256
    hashed = hashlib.sha256(salted_password.encode('utf-8')).hexdigest()
    return hashed


def verify_password(password: str, salt: str, hashed_password: str) -> bool:
    """
    Verify password against stored hash
    """
    computed_hash = hash_password(password, salt)
    return computed_hash == hashed_password


def create_password_hash(password: str) -> Tuple[str, str]:
    """
    Create a hashed password with salt
    Returns: (hashed_password, salt)
    """
    salt = generate_salt()
    hashed = hash_password(password, salt)
    return hashed, salt


async def get_current_user_from_token(token: str):
    """
    Get user from JWT token
    Returns user_id or None
    """
    try:
        import jwt
        from config import settings
        from server import get_database
        
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        if email:
            db = get_database()
            user = await db.users.find_one({"email": email})
            if user:
                return str(user["_id"])
    except Exception:
        pass
    return None

