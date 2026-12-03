from typing import Literal

from pydantic import BaseModel, Field

from app.models.base import utcnow
from app.models.user import User


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    avatar_url: str | None
    preferred_locale: str
    is_admin: bool
    email_verified: bool
    can_create_apps: bool


def to_user_out(user: User) -> UserOut:
    """Maps a User document to the public response shape. Hashes and lockout state are excluded."""
    return UserOut(
        id=str(user.id),
        email=user.email,
        display_name=user.display_name,
        avatar_url=user.avatar_url,
        preferred_locale=user.preferred_locale,
        is_admin=user.is_admin,
        email_verified=user.email_verified,
        can_create_apps=user.can_create_apps(utcnow()),
    )


class UserUpdateIn(BaseModel):
    """Profile fields a user may change. None means the field is left unchanged."""

    display_name: str | None = Field(default=None, max_length=80)
    avatar_url: str | None = Field(default=None, max_length=2048, pattern=r"^(https?://\S+)?$")
    preferred_locale: Literal["en", "he"] | None = None


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=8, max_length=256)
