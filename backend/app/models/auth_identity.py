from datetime import datetime
from typing import Literal

from beanie import Document
from beanie.odm.fields import PydanticObjectId
from pydantic import Field
from pymongo import ASCENDING, IndexModel

from app.models.base import utcnow

AuthProvider = Literal["password", "google"]


class AuthIdentity(Document):
    user_id: PydanticObjectId
    provider: AuthProvider
    provider_user_id: str
    password_hash: str | None = None
    created_at: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "auth_identities"
        indexes = [
            IndexModel([("provider", ASCENDING), ("provider_user_id", ASCENDING)], unique=True),
            IndexModel([("user_id", ASCENDING)]),
        ]
