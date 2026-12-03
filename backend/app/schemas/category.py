from beanie.odm.fields import PydanticObjectId
from pydantic import BaseModel, Field

from app.schemas.common import LocalizedStr
from app.services.i18n import resolve


class CategoryIn(BaseModel):
    slug: str = Field(min_length=1, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: LocalizedStr
    icon: str = ""
    order: int = 0
    parentId: PydanticObjectId | None = None


class CategoryOut(BaseModel):
    id: str
    slug: str
    name: str  # resolved to request locale
    icon: str
    order: int
    parentId: str | None = None


def to_out(cat, locale: str) -> CategoryOut:
    """Maps a Category document to its API shape, resolving the name for `locale`."""
    return CategoryOut(
        id=str(cat.id),
        slug=cat.slug,
        name=resolve(cat.name, locale),
        icon=cat.icon,
        order=cat.order,
        parentId=str(cat.parentId) if cat.parentId else None,
    )
