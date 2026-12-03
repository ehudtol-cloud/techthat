"""One-off migration: renames the app status "pending" to "pending-create".

Steps (idempotent; safe to run more than once):
1. apps: set status "pending" to "pending-create".

Run from the backend folder:  python -m scripts.migrate_pending_status
"""

import asyncio

from app.config import get_settings
from app.db import init_db
from app.models.app_doc import AppDoc


async def main() -> None:
    await init_db()
    settings = get_settings()

    result = await AppDoc.get_motor_collection().update_many(
        {"status": "pending"},
        {"$set": {"status": "pending-create"}},
    )
    print(f"Apps moved from pending to pending-create: {result.modified_count}")

    print(f"Migration complete for database {settings.mongo_db_name}.")


if __name__ == "__main__":
    asyncio.run(main())
