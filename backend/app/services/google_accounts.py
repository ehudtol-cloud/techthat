"""Maps a verified Google identity to a VibeDir account."""

from app.config import get_settings
from app.models.auth_identity import AuthIdentity
from app.models.base import utcnow
from app.models.user import User

GOOGLE_PROVIDER = "google"


class GoogleLoginRefused(Exception):
    """Raised when a Google sign-in must not create or link a session. `code` is the login error code."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _require_active(user: User | None) -> User:
    """Returns the user when it can sign in.

    Errors: GoogleLoginRefused("account_unavailable") when the user is missing or not active.
    """
    if user is None or user.status != "active":
        raise GoogleLoginRefused("account_unavailable")
    return user


async def resolve_google_user(claims: dict, preferred_locale: str) -> User:
    """Finds, links, or creates the account for verified Google claims.

    Rules:
    - A known Google subject signs in to its linked account.
    - Otherwise the Google email must be verified. An existing account with that email is linked
      (and marked verified). If none exists, a new verified account is created, with admin rights
      when the email is in ADMIN_EMAILS.

    Input: id_token claims (sub, email, email_verified, name, picture) and the locale for new accounts.
    Output: the active User to sign in.
    Errors: GoogleLoginRefused with code "google_unverified_email" or "account_unavailable".
    DuplicateKeyError is raised on a concurrent first sign-in and must be handled by the caller.
    """
    subject = str(claims["sub"])
    identity = await AuthIdentity.find_one(
        AuthIdentity.provider == GOOGLE_PROVIDER,
        AuthIdentity.provider_user_id == subject,
    )
    if identity is not None:
        return _require_active(await User.get(identity.user_id))

    if claims.get("email_verified") is not True or not claims.get("email"):
        raise GoogleLoginRefused("google_unverified_email")
    email = str(claims["email"]).strip().lower()

    user = await User.find_one(User.email == email)
    if user is not None:
        _require_active(user)
        user.email_verified = True
        user.updated_at = utcnow()
        await user.save()
    else:
        user = User(
            email=email,
            display_name=str(claims.get("name") or "")[:80],
            avatar_url=claims.get("picture") or None,
            preferred_locale=preferred_locale,
            is_admin=email in get_settings().admin_email_set,
            email_verified=True,
        )
        await user.insert()

    await AuthIdentity(
        user_id=user.id,
        provider=GOOGLE_PROVIDER,
        provider_user_id=subject,
    ).insert()
    return user
