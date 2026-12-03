from fastapi import APIRouter, Depends

from app.auth.deps import get_current_user
from app.models.base import utcnow
from app.models.user import User
from app.schemas.user import UserOut, UserUpdateIn, to_user_out

router = APIRouter(prefix="/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
async def update_me(payload: UserUpdateIn, user: User = Depends(get_current_user)) -> UserOut:
    """Updates the signed-in user's profile. Omitted fields are left unchanged.

    Input: display_name (max 80 characters), avatar_url (http(s) URL, or "" to clear),
    preferred_locale ("en" or "he").
    Output: the updated user.
    Errors: 401 when not signed in. 422 when a field is invalid.
    """
    changes = payload.model_dump(exclude_none=True)
    if changes.get("avatar_url") == "":
        changes["avatar_url"] = None
    if "display_name" in changes:
        changes["display_name"] = changes["display_name"].strip()

    for field, value in changes.items():
        setattr(user, field, value)
    user.updated_at = utcnow()
    await user.save()
    return to_user_out(user)
