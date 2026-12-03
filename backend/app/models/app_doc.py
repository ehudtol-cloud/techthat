from datetime import datetime
from typing import Literal

from beanie import Document
from beanie.odm.fields import PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING, IndexModel

from app.models.base import utcnow
from app.schemas.common import Image, LocalizedStr, Screenshot


class Link(BaseModel):
    platform: str  # ios | android | web
    url: str
    verified: bool = False


class Vibe(BaseModel):
    tools: list[str] = []
    models: list[str] = []
    db: list[str] = []
    stack: list[str] = []
    buildTimeHours: float | None = None
    description: str | None = None
    promptsUrl: str | None = None


class Pricing(BaseModel):
    model: str = "free"  # free | freemium | paid | subscription
    priceText: str | None = None


AppStatus = Literal[
    "pending-create",
    "pending-update",
    "pending-delete",
    "published",
    "rejected",
    "unlisted",
    "dead_link",
]


class AppDoc(Document):
    slug: str
    name: LocalizedStr
    tagline: LocalizedStr
    description: LocalizedStr
    logo: Image
    screenshots: list[Screenshot] = []
    videoUrl: str | None = None

    links: list[Link] = []
    platforms: list[str] = []

    creator_id: PydanticObjectId | None = None
    owner_id: PydanticObjectId | None = None
    submittedBy: PydanticObjectId | None = None
    categoryIds: list[PydanticObjectId] = []
    primaryCategoryId: PydanticObjectId | None = None
    tags: list[str] = []

    vibe: Vibe = Vibe()
    pricing: Pricing = Pricing()
    languages: list[str] = []
    targetAudience: str | None = None

    status: AppStatus = "published"
    # Status saved when an owner requests removal, so an admin can restore it.
    statusBeforeDelete: AppStatus | None = None
    featured: bool = False
    lastLinkCheckAt: datetime | None = None

    createdAt: datetime = Field(default_factory=utcnow)
    updatedAt: datetime = Field(default_factory=utcnow)
    publishedAt: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "apps"
        indexes = [
            IndexModel([("slug", ASCENDING)], unique=True),
            IndexModel([("owner_id", ASCENDING)]),
            IndexModel([("status", ASCENDING), ("primaryCategoryId", ASCENDING)]),
            IndexModel([("status", ASCENDING), ("categoryIds", ASCENDING)]),
            IndexModel(
                [("status", ASCENDING), ("featured", ASCENDING), ("publishedAt", DESCENDING)]
            ),
        ]
