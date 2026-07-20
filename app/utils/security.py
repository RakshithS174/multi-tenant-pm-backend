"""Password hashing and JWT access/refresh token utilities."""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from flask import current_app

from app.utils.exceptions import UnauthorizedError


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def _encode_token(payload: dict, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    to_encode = payload.copy()
    to_encode.update({
        "iat": now,
        "exp": now + expires_delta,
        "jti": str(uuid.uuid4()),
    })
    secret = current_app.config["JWT_SECRET_KEY"]
    algorithm = current_app.config["JWT_ALGORITHM"]
    return jwt.encode(to_encode, secret, algorithm=algorithm)


def generate_access_token(user_id: str, organization_id: str, role: str) -> str:
    """Generate a short-lived JWT access token."""
    minutes = current_app.config["JWT_ACCESS_TOKEN_EXPIRES_MINUTES"]
    payload = {
        "sub": user_id,
        "organization_id": organization_id,
        "role": role,
        "type": "access",
    }
    return _encode_token(payload, timedelta(minutes=minutes))


def generate_refresh_token(user_id: str, organization_id: str, role: str) -> str:
    """Generate a long-lived JWT refresh token."""
    days = current_app.config["JWT_REFRESH_TOKEN_EXPIRES_DAYS"]
    payload = {
        "sub": user_id,
        "organization_id": organization_id,
        "role": role,
        "type": "refresh",
    }
    return _encode_token(payload, timedelta(days=days))


def decode_token(token: str) -> dict:
    """Decode and validate a JWT, raising UnauthorizedError on failure."""
    secret = current_app.config["JWT_SECRET_KEY"]
    algorithm = current_app.config["JWT_ALGORITHM"]
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm])
        return payload
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Token has expired")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid token")
