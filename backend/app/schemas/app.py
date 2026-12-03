from datetime import datetime

from beanie.odm.fields import PydanticObjectId
from pydantic import BaseModel, Field, field_validator

from app.models.app_doc import AppStatus, Link, Pricing, Vibe
from app.schemas.common import Image, LocalizedStr, Screenshot
from app.schemas.category import CategoryOut
from app.services.links import validate_platform_url


def _check_links(links: list[Link] | None) -> list[Link] | None:
    for link in links or []:
        try:
            validate_platform_url(link.platform, link.url)
        except ValueError as e:
            raise ValueError(f"links[{link.platform}]: {e}") from e
    return links


class AppIn(BaseModel):
    # Optional id chosen by the client, so uploads can be filed under the app's folder before it is saved.
    id: PydanticObjectId | None = None
    name: LocalizedStr
    tagline: LocalizedStr
    description: LocalizedStr
    logo: Image
    screenshots: list[Screenshot] = []
    videoUrl: str | None = None
    links: list[Link] = []
    primaryCategoryId: PydanticObjectId
    categoryIds: list[PydanticObjectId] = []
    tags: list[str] = []
    vibe: Vibe = Vibe()
    pricing: Pricing = Pricing()
    languages: list[str] = []
    targetAudience: str | None = None
    featured: bool = False
    status: AppStatus = "published"

    @field_validator("links")
    @classmethod
    def check_platform_urls(cls, v: list[Link]) -> list[Link]:
        return _check_links(v)


class AppCreatorOut(BaseModel):
    id: str
    displayName: str


class PendingCountOut(BaseModel):
    count: int


class AppCardOut(BaseModel):
    id: str
    slug: str
    name: str  # resolved
    tagline: str  # resolved
    logo: Image  # resolved
    platforms: list[str]
    status: AppStatus
    primaryCategory: CategoryOut | None = None
    categoryIds: list[str] = []
    pricingModel: str


class AppDetailOut(BaseModel):
    id: str
    slug: str
    name: str
    nameLocalized: LocalizedStr | None = None
    tagline: str
    taglineLocalized: LocalizedStr | None = None
    description: str
    descriptionLocalized: LocalizedStr | None = None
    logo: Image
    screenshots: list[Screenshot]
    videoUrl: str | None
    links: list[Link]
    platforms: list[str]
    creator: AppCreatorOut | None
    primaryCategory: CategoryOut | None
    categories: list[CategoryOut]
    tags: list[str]
    vibe: Vibe
    pricing: Pricing
    languages: list[str]
    targetAudience: str | None
    featured: bool
    status: str
    publishedAt: str | None
    createdAt: datetime
    updatedAt: datetime


class AppUpdateBase(BaseModel):
    """Partial update of content fields; all optional. Only provided fields are applied."""

    name: LocalizedStr | None = None
    tagline: LocalizedStr | None = None
    description: LocalizedStr | None = None
    logo: Image | None = None
    screenshots: list[Screenshot] | None = None
    videoUrl: str | None = None
    links: list[Link] | None = None
    primaryCategoryId: PydanticObjectId | None = None
    categoryIds: list[PydanticObjectId] | None = None
    tags: list[str] | None = None
    vibe: Vibe | None = None
    pricing: Pricing | None = None
    languages: list[str] | None = None
    targetAudience: str | None = None

    @field_validator("links")
    @classmethod
    def check_platform_urls(cls, v: list[Link] | None) -> list[Link] | None:
        return _check_links(v)


class AppOwnerUpdate(AppUpdateBase):
    """Owner edit: content fields only. Status and featured are admin-controlled."""


class AppUpdate(AppUpdateBase):
    """Admin edit: content fields plus status and featured."""

    featured: bool | None = None
    status: AppStatus | None = None
