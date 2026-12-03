from beanie import PydanticObjectId
from fastapi import Cookie, Depends, Header, HTTPException, Request

from app.auth.api_tokens import find_user_by_api_token
from app.auth.security import decode_access_token
from app.models.user import User

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def _bearer_token(authorization: str | None) -> str | None:
    """Returns the token from an 'Authorization: Bearer <token>' header, or None."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return authorization[len("Bearer "):].strip() or None


async def get_current_user_optional(
    access_token: str | None = Cookie(default=None),
    authorization: str | None = Header(default=None),
) -> User | None:
    """Returns the active user for a valid Bearer API token or access cookie, or None.

    A Bearer header, when present, alone determines the caller and the cookie is ignored.
    Output: User, or None when the credentials are missing, invalid, or the account is not active.
    """
    if authorization is not None:
        raw = _bearer_token(authorization)
        return await find_user_by_api_token(raw) if raw else None
    if not access_token:
        return None
    user_id = decode_access_token(access_token)
    if user_id is None or not PydanticObjectId.is_valid(user_id):
        return None
    user = await User.get(PydanticObjectId(user_id))
    if user is None or user.status != "active":
        return None
    return user


async def get_current_user(user: User | None = Depends(get_current_user_optional)) -> User:
    """Returns the signed-in active user.

    Errors: 401 when the request is not signed in.
    """
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


async def require_verified_email(user: User = Depends(get_current_user)) -> User:
    """Returns the signed-in user whose email is verified.

    Errors: 401 when not signed in; 403 when the email is not verified.
    """
    if not user.email_verified:
        raise HTTPException(status_code=403, detail="Email verification required")
    return user


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """Returns the signed-in admin user.

    Errors: 401 when not signed in; 403 when the user is not an admin.
    """
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


async def require_csrf_header(
    request: Request,
    x_requested_with: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
) -> None:
    """Requires the X-Requested-With header on state-changing requests that use cookie auth.

    Cross-site forms cannot send custom headers, so this blocks CSRF. Bearer requests are
    exempt because browsers do not attach Authorization headers automatically.
    Errors: 403 when the header is missing on POST, PUT, PATCH, or DELETE.
    """
    if request.method in SAFE_METHODS or authorization is not None:
        return
    if not x_requested_with:
        raise HTTPException(status_code=403, detail="Missing X-Requested-With header")
