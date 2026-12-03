import uuid
from datetime import timedelta

from beanie import PydanticObjectId
from beanie.odm.queries.update import UpdateResponse

from app.auth.security import hash_token, new_opaque_token
from app.config import get_settings
from app.models.base import utcnow
from app.models.session import AuthSession


async def create_session(user_id: PydanticObjectId, family_id: str | None = None) -> str:
    """Stores a refresh session and returns the raw refresh token for the cookie.

    Input: user_id; optional family_id to continue an existing rotation chain.
    Output: raw refresh token. Only its hash is stored.
    """
    raw_token = new_opaque_token()
    ttl = timedelta(days=get_settings().refresh_token_ttl_days)
    await AuthSession(
        user_id=user_id,
        family_id=family_id or str(uuid.uuid4()),
        refresh_token_hash=hash_token(raw_token),
        expires_at=utcnow() + ttl,
    ).insert()
    return raw_token


async def find_session(raw_token: str) -> AuthSession | None:
    """Returns the session for a raw refresh token, or None if unknown."""
    return await AuthSession.find_one(
        AuthSession.refresh_token_hash == hash_token(raw_token)
    )


async def claim_session(session: AuthSession) -> bool:
    """Atomically revokes an unrevoked session.

    Output: True if this call revoked it. False means it was already revoked,
    so concurrent refreshes with the same token cannot both succeed.
    """
    claimed = await AuthSession.find_one(
        {"_id": session.id, "revoked_at": None}
    ).update(
        {"$set": {"revoked_at": utcnow()}},
        response_type=UpdateResponse.NEW_DOCUMENT,
    )
    return claimed is not None


async def revoke_session(session_id: PydanticObjectId) -> None:
    """Revokes one session. Already revoked sessions are left unchanged."""
    await AuthSession.find({"_id": session_id, "revoked_at": None}).update(
        {"$set": {"revoked_at": utcnow()}}
    )


async def revoke_family(family_id: str) -> None:
    """Revokes every active session in a rotation chain, used when a token is reused."""
    await AuthSession.find({"family_id": family_id, "revoked_at": None}).update(
        {"$set": {"revoked_at": utcnow()}}
    )


async def revoke_user_sessions(
    user_id: PydanticObjectId, except_session_id: PydanticObjectId | None = None
) -> None:
    """Revokes all active sessions of a user, optionally keeping one session active."""
    query: dict = {"user_id": user_id, "revoked_at": None}
    if except_session_id is not None:
        query["_id"] = {"$ne": except_session_id}
    await AuthSession.find(query).update({"$set": {"revoked_at": utcnow()}})
