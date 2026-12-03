import hashlib
import secrets
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import get_settings
from app.models.base import utcnow

_hasher = PasswordHasher()  # argon2id with library defaults

# Checked against when an email is unknown so unknown and known accounts take similar time.
DUMMY_PASSWORD_HASH = _hasher.hash("dummy-password-for-timing")

ACCESS_TOKEN_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Returns an argon2id hash of the password."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Returns True when the password matches the hash. Malformed hashes return False."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def new_opaque_token() -> str:
    """Returns a random URL-safe token for cookies and emailed links."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Returns the SHA-256 hex digest that is stored in place of the raw token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: str) -> str:
    """Returns a signed JWT access token for the user, valid for ACCESS_TOKEN_TTL_MIN minutes."""
    settings = get_settings()
    now = utcnow()
    claims = {
        "sub": user_id,
        "typ": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_ttl_min),
    }
    return jwt.encode(claims, settings.jwt_secret, algorithm=ACCESS_TOKEN_ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Returns the user id from a valid, unexpired access token, or None."""
    try:
        claims = jwt.decode(
            token, get_settings().jwt_secret, algorithms=[ACCESS_TOKEN_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None
    if claims.get("typ") != "access":
        return None
    return claims.get("sub")
