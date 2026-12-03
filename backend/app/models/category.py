from datetime import datetime
from typing import Literal

from beanie import Document
from beanie.odm.fields import PydanticObjectId
from pydantic import Field
from pymongo import ASCENDING, IndexModel

from app.models.base import utcnow
from app.schemas.common import LocalizedStr

CategoryStatus = Literal["active", "hidden"]
CATEGORY_ACTIVE: CategoryStatus = "active"


class Category(Document):
    slug: str
    name: LocalizedStr
    icon: str = ""
    order: int = 0
    parentId: PydanticObjectId | None = None
    status: CategoryStatus = CATEGORY_ACTIVE
    createdAt: datetime = Field(default_factory=utcnow)
    updatedAt: datetime = Field(default_factory=utcnow)

    class Settings:
        name = "categories"
        indexes = [
            IndexModel([("slug", ASCENDING)], unique=True),
            IndexModel([("status", ASCENDING), ("order", ASCENDING)]),
        ]
