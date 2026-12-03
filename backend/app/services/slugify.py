import re
import unicodedata

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError


def slugify(text: str) -> str:
    """Latin, URL-safe slug. Non-Latin characters are transliterated where possible."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "item"


async def slug_taken(model, slug: str) -> bool:
    return await model.find_one(model.slug == slug) is not None


async def ensure_slug_available(model, slug: str) -> None:
    if await slug_taken(model, slug):
        raise HTTPException(status_code=409, detail="Slug already exists")


async def insert_or_conflict(doc) -> None:
    try:
        await doc.insert()
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Slug already exists")
