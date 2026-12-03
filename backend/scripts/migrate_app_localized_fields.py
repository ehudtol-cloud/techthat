"""One-off migration: converts legacy app fields to the current localized shapes.

Steps (idempotent; safe to run more than once):
1. name: plain string -> LocalizedStr keyed by locale ("he" when Hebrew, else "en").
2. logo: a single image. Legacy icon, or a locale-keyed logo map from an earlier run, becomes one image; the icon field is unset.
3. tags: a single list of strings. A locale-keyed tags map from an earlier run is unwrapped to its list.

Run from the backend folder:  python -m scripts.migrate_app_localized_fields
"""

import asyncio
import re

from app.config import get_settings
from app.db import init_db
from app.models.app_doc import AppDoc

HEBREW = re.compile(r"[\u0590-\u05FF]")


def _locale_for(texts: list[str]) -> str:
    return "he" if any(HEBREW.search(t) for t in texts) else "en"


def _pick(mapping: dict):
    """Returns the English value, else the first non-empty value in a locale-keyed map (None when empty)."""
    if mapping.get("en"):
        return mapping["en"]
    return next((v for v in mapping.values() if v), None)


def _update_for(doc: dict) -> dict:
    """Returns the Mongo update operators that bring one app document up to date (empty when none)."""
    to_set: dict = {}
    to_unset: dict = {}

    name = doc.get("name")
    if isinstance(name, str):
        to_set["name"] = {_locale_for([name]): name}

    logo = doc.get("logo")
    if isinstance(logo, dict) and "url" not in logo:
        logo = _pick(logo)
    if not logo and doc.get("icon"):
        logo = doc["icon"]
    if logo and logo != doc.get("logo"):
        to_set["logo"] = logo
    if "icon" in doc:
        to_unset["icon"] = ""

    tags = doc.get("tags")
    if isinstance(tags, dict):
        to_set["tags"] = _pick(tags) or []

    update: dict = {}
    if to_set:
        update["$set"] = to_set
    if to_unset:
        update["$unset"] = to_unset
    return update


async def main() -> None:
    await init_db()
    settings = get_settings()
    collection = AppDoc.get_motor_collection()

    changed = 0
    async for doc in collection.find({}):
        update = _update_for(doc)
        if update:
            await collection.update_one({"_id": doc["_id"]}, update)
            changed += 1
            print(f"Migrated app: {doc.get('slug')}")

    print(f"Apps migrated: {changed}")
    print(f"Migration complete for database {settings.mongo_db_name}.")


if __name__ == "__main__":
    asyncio.run(main())
