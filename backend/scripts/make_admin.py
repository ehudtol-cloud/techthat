"""Grants admin rights to an existing user.

Usage (from the backend folder):
    python -m scripts.make_admin <email>
"""

import asyncio
import sys

from app.db import init_db
from app.models.user import User


async def promote(email: str) -> User:
    """Sets is_admin on the user with this email. Requires init_db() to have run.

    Input: email, matched case-insensitively.
    Output: the updated User.
    Errors: LookupError when no user has this email.
    """
    normalized = email.strip().lower()
    user = await User.find_one(User.email == normalized)
    if user is None:
        raise LookupError(f"no user with email {normalized!r}")
    user.is_admin = True
    await user.save()
    return user


async def main(email: str) -> None:
    await init_db()
    user = await promote(email)
    print(f"{user.email} is now an admin")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m scripts.make_admin <email>")
    try:
        asyncio.run(main(sys.argv[1]))
    except LookupError as exc:
        sys.exit(str(exc))
