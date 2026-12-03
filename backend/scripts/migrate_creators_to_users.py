"""One-off migration: replaces the creators collection with users as app creators/owners.

Steps (idempotent; safe to run more than once):
1. apps: set creator_id and owner_id to null where creator_id is missing (old creatorId is not mapped).
2. apps: unset the legacy creatorId field.
3. users: unset the legacy creator_id field.
4. Drop the creators collection.

Run from the backend folder:  python -m scripts.migrate_creators_to_users
"""

import asyncio

from app.config import get_settings
from app.db import init_db
from app.models.app_doc import AppDoc
from app.models.user import User


async def main() -> None:
    await init_db()
    settings = get_settings()
    db = AppDoc.get_motor_collection().database

    result = await AppDoc.get_motor_collection().update_many(
        {"creator_id": {"$exists": False}},
        {"$set": {"creator_id": None, "owner_id": None}},
    )
    print(f"Apps given creator_id/owner_id = null: {result.modified_count}")

    result = await AppDoc.get_motor_collection().update_many(
        {"creatorId": {"$exists": True}},
        {"$unset": {"creatorId": ""}},
    )
    print(f"Apps with legacy creatorId unset: {result.modified_count}")

    result = await User.get_motor_collection().update_many(
        {"creator_id": {"$exists": True}},
        {"$unset": {"creator_id": ""}},
    )
    print(f"Users with legacy creator_id unset: {result.modified_count}")

    names = await db.list_collection_names()
    if "creators" in names:
        await db["creators"].drop()
        print("Dropped the creators collection.")
    else:
        print("No creators collection found.")

    print(f"Migration complete for database {settings.mongo_db_name}.")


if __name__ == "__main__":
    asyncio.run(main())
