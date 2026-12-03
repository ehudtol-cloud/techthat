from app.auth.security import hash_password
from app.models.auth_identity import AuthIdentity
from app.models.base import utcnow
from app.models.user import User


async def store_password(user: User, password: str) -> None:
    """Sets the password identity (creating it if missing) and clears lockout state.

    Input: the user and the new plain-text password. Stores only the argon2 hash.
    """
    password_hash = hash_password(password)
    identity = await AuthIdentity.find_one(
        AuthIdentity.user_id == user.id, AuthIdentity.provider == "password"
    )
    if identity is None:
        await AuthIdentity(
            user_id=user.id,
            provider="password",
            provider_user_id=user.email,
            password_hash=password_hash,
        ).insert()
    else:
        identity.password_hash = password_hash
        await identity.save()

    now = utcnow()
    user.password_changed_at = now
    user.failed_login_attempts = 0
    user.locked_until = None
    user.updated_at = now
    await user.save()
