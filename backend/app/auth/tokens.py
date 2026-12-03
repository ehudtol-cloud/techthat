from datetime import timedelta

from beanie import PydanticObjectId
from beanie.odm.queries.update import UpdateResponse

from app.auth.security import hash_token, new_opaque_token
from app.models.auth_token import AuthToken, AuthTokenType
from app.models.base import utcnow

TOKEN_TTL: dict[AuthTokenType, timedelta] = {
    "verify_email": timedelta(hours=24),
    "reset_password": timedelta(hours=1),
}


async def create_auth_token(user_id: PydanticObjectId, token_type: AuthTokenType) -> str:
    """Creates a single-use email token and returns the raw value for the link.

    Input: user_id and token type (verify_email or reset_password).
    Output: raw token. Only its hash is stored.
    """
    raw_token = new_opaque_token()
    await AuthToken(
        user_id=user_id,
        type=token_type,
        token_hash=hash_token(raw_token),
        expires_at=utcnow() + TOKEN_TTL[token_type],
    ).insert()
    return raw_token


async def consume_auth_token(raw_token: str, token_type: AuthTokenType) -> PydanticObjectId | None:
    """Marks a valid token as used and returns its user id.

    Output: user_id, or None when the token is unknown, expired, of another type, or already used.
    """
    token = await AuthToken.find_one(
        AuthToken.token_hash == hash_token(raw_token), AuthToken.type == token_type
    )
    if token is None or token.expires_at <= utcnow():
        return None
    claimed = await AuthToken.find_one({"_id": token.id, "used_at": None}).update(
        {"$set": {"used_at": utcnow()}},
        response_type=UpdateResponse.NEW_DOCUMENT,
    )
    return token.user_id if claimed is not None else None
