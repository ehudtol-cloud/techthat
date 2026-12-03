"""Delete a category by slug.

Run from the backend folder:  python -m scripts.delete_category <slug>
"""

import asyncio
import sys

from app.db import init_db
from app.models.category import Category


async def main(slug: str) -> None:
    await init_db()
    result = await Category.find(Category.slug == slug).delete()
    deleted = result.deleted_count if result else 0
    print(f"deleted {deleted} categor(ies) with slug={slug!r}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m scripts.delete_category <slug>")
    asyncio.run(main(sys.argv[1]))
