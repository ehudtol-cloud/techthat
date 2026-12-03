from beanie import PydanticObjectId

from app.auth.security import hash_token, new_opaque_token
from app.models.api_token import ApiToken
from app.models.base import utcnow
from app.models.user import User


async def create_api_token(user_id: PydanticObjectId, name: str) -> str:
    """Creates a personal API token and returns the raw value. Only its hash is stored.

    Input: owner user_id and a label for the token.
    Output: raw token, shown once.
    """
    raw_token = new_opaque_token()
    await ApiToken(user_id=user_id, name=name, token_hash=hash_token(raw_token)).insert()
    return raw_token


async def find_user_by_api_token(raw_token: str) -> User | None:
    """Returns the active user owning a non-revoked token and records the use time.

    Output: User, or None when the token is unknown, revoked, or the account is not active.
    """
    token = await ApiToken.find_one(
        ApiToken.token_hash == hash_token(raw_token), ApiToken.revoked_at == None  # noqa: E711
    )
    if token is None:
        return None
    user = await User.get(token.user_id)
    if user is None or user.status != "active":
        return None
    token.last_used_at = utcnow()
    await token.save()
    return user
