"""Issues a personal API token for an existing user. The raw token is printed once.

Usage (from the backend folder):
    python -m scripts.create_api_token <email> <token name>

Store the printed token as LOADER_API_TOKEN for the app loader. It is not shown again.
"""

import asyncio
import sys

from app.auth.api_tokens import create_api_token
from app.db import init_db
from app.models.user import User


async def issue(email: str, name: str) -> str:
    """Creates a token owned by the user with this email.

    Input: email (case-insensitive) and a label for the token.
    Output: the raw token.
    Errors: LookupError when no user has this email; ValueError when the name is blank.
    """
    if not name.strip():
        raise ValueError("token name must not be blank")
    normalized = email.strip().lower()
    user = await User.find_one(User.email == normalized)
    if user is None:
        raise LookupError(f"no user with email {normalized!r}")
    return await create_api_token(user.id, name.strip())


async def main(email: str, name: str) -> None:
    await init_db()
    raw_token = await issue(email, name)
    print(f"Created API token '{name}' for {email.strip().lower()}:")
    print(raw_token)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m scripts.create_api_token <email> <token name>")
    try:
        asyncio.run(main(sys.argv[1], sys.argv[2]))
    except (LookupError, ValueError) as exc:
        sys.exit(str(exc))
