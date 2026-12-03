from datetime import datetime, timedelta
from typing import Literal

from beanie import Document
from pydantic import Field
from pymongo import ASCENDING, IndexModel

from app.models.base import utcnow

UserStatus = Literal["active", "inactive", "suspended", "deleted"]

# Unverified users may add apps only within this window after registering.
EMAIL_VERIFICATION_WINDOW = timedelta(hours=24)


class User(Document):
    email: str
    display_name: str = ""
    avatar_url: str | None = None
    preferred_locale: Literal["en", "he"] = "en"
    is_admin: bool = False
    email_verified: bool = False
    status: UserStatus = "active"
    failed_login_attempts: int = 0
    locked_until: datetime | None = None
    password_changed_at: datetime | None = None
    last_login_at: datetime | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    def can_create_apps(self, now: datetime) -> bool:
        """True when the email is verified or the verification window is still open."""
        return self.email_verified or now < self.created_at + EMAIL_VERIFICATION_WINDOW

    class Settings:
        name = "users"
        indexes = [
            IndexModel([("email", ASCENDING)], unique=True),
        ]
