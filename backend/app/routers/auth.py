from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Request, Response
from pymongo.errors import DuplicateKeyError

from app.auth.audit import client_ip, log_auth_event
from app.auth.cookies import clear_auth_cookies, set_auth_cookies
from app.auth.deps import get_current_user
from app.auth.ratelimit import limiter
from app.auth.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    hash_password,
    verify_password,
)
from app.auth.sessions import (
    claim_session,
    create_session,
    find_session,
    revoke_family,
    revoke_session,
    revoke_user_sessions,
)
from app.auth.tokens import consume_auth_token, create_auth_token
from app.config import get_settings
from app.models.auth_identity import AuthIdentity
from app.models.base import utcnow
from app.models.user import User
from app.schemas.auth import EmailIn, LoginIn, OkOut, RegisterIn, ResetPasswordIn, TokenIn
from app.schemas.user import ChangePasswordIn, UserOut, to_user_out
from app.services import email as email_service
from app.services.passwords import store_password

router = APIRouter(prefix="/auth", tags=["auth"])

MAX_FAILED_LOGINS = 5
LOCKOUT_DURATION = timedelta(minutes=15)
REGISTER_LIMIT = "5/minute"
LOGIN_LIMIT = "10/minute"
RESEND_LIMIT = "5/minute"
FORGOT_LIMIT = "5/minute"

INVALID_CREDENTIALS_DETAIL = "Invalid email or password"


def _invalid_credentials() -> HTTPException:
    # One message for every login failure so responses do not reveal which check failed.
    return HTTPException(status_code=401, detail=INVALID_CREDENTIALS_DETAIL)


def _unauthorized(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(status_code=401, detail=detail)


async def _send_verification_email(user: User) -> None:
    token = await create_auth_token(user.id, "verify_email")
    link = f"{get_settings().frontend_base_url}/{user.preferred_locale}/verify-email?token={token}"
    await email_service.get_email_sender().send(
        to=user.email,
        subject="Verify your email",
        text=f"Verify your email address: {link}",
    )


async def _send_reset_email(user: User) -> None:
    token = await create_auth_token(user.id, "reset_password")
    link = f"{get_settings().frontend_base_url}/{user.preferred_locale}/reset-password?token={token}"
    await email_service.get_email_sender().send(
        to=user.email,
        subject="Reset your password",
        text=f"Reset your password: {link}",
    )


async def _send_verification_if_unverified(email: str) -> None:
    # Runs as a background task so response timing does not reveal whether the account exists.
    user = await User.find_one(User.email == email)
    if user is not None and user.status == "active" and not user.email_verified:
        await _send_verification_email(user)


async def _send_reset_if_account_exists(email: str) -> None:
    # Runs as a background task so response timing does not reveal whether the account exists.
    user = await User.find_one(User.email == email)
    if user is not None and user.status == "active":
        await _send_reset_email(user)


def _invalid_link() -> HTTPException:
    return HTTPException(status_code=400, detail="This link is invalid or has expired")


@router.post("/register", response_model=UserOut, status_code=201)
@limiter.limit(REGISTER_LIMIT)
async def register(
    request: Request, payload: RegisterIn, background_tasks: BackgroundTasks
) -> UserOut:
    """Creates an unverified account and emails a verification link.

    The email is sent after the response so an SMTP failure does not fail registration.

    Input: email, password (8 to 256 characters), preferred_locale ("en" or "he").
    Output: the created user. No session is created.
    Errors: 409 when the email is already registered. 429 when rate limited.
    """
    user = User(
        email=payload.email,
        preferred_locale=payload.preferred_locale,
        is_admin=payload.email in get_settings().admin_email_set,
    )
    try:
        await user.insert()
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="Email already registered")

    await AuthIdentity(
        user_id=user.id,
        provider="password",
        provider_user_id=payload.email,
        password_hash=hash_password(payload.password),
    ).insert()
    background_tasks.add_task(_send_verification_email, user)
    log_auth_event("register", str(user.id), client_ip(request))
    return to_user_out(user)


@router.post("/login", response_model=UserOut)
@limiter.limit(LOGIN_LIMIT)
async def login(request: Request, payload: LoginIn, response: Response) -> UserOut:
    """Signs in with email and password and sets the auth cookies.

    Input: email and password.
    Output: the user. Sets access_token and refresh_token cookies.
    Errors: 401 with one generic message for any failure, including lockout.
    Accounts lock for 15 minutes after 5 failed attempts. 429 when rate limited.
    """
    ip = client_ip(request)
    user = await User.find_one(User.email == payload.email)
    if user is None:
        verify_password(DUMMY_PASSWORD_HASH, payload.password)
        log_auth_event("login_failed", None, ip)
        raise _invalid_credentials()

    now = utcnow()
    if user.locked_until is not None and user.locked_until > now:
        log_auth_event("login_locked", str(user.id), ip)
        raise _invalid_credentials()

    identity = await AuthIdentity.find_one(
        AuthIdentity.user_id == user.id, AuthIdentity.provider == "password"
    )
    password_ok = (
        identity is not None
        and identity.password_hash is not None
        and verify_password(identity.password_hash, payload.password)
    )
    if not password_ok:
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= MAX_FAILED_LOGINS:
            user.locked_until = now + LOCKOUT_DURATION
            user.failed_login_attempts = 0
        await user.save()
        log_auth_event("login_failed", str(user.id), ip)
        raise _invalid_credentials()

    if user.status != "active":
        log_auth_event("login_inactive", str(user.id), ip)
        raise _invalid_credentials()

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    await user.save()

    refresh_token = await create_session(user.id)
    set_auth_cookies(response, create_access_token(str(user.id)), refresh_token)
    log_auth_event("login", str(user.id), ip)
    return to_user_out(user)


@router.post("/refresh", response_model=UserOut)
async def refresh(
    request: Request,
    response: Response,
    refresh_token: str | None = Cookie(default=None),
) -> UserOut:
    """Rotates the refresh token and issues a new access token.

    Output: the user. Sets new access_token and refresh_token cookies.
    Errors: 401 when the token is missing, unknown, expired, or revoked, or the account
    is not active. Reusing a rotated token revokes its whole session family.
    """
    ip = client_ip(request)
    if not refresh_token:
        raise _unauthorized()

    session = await find_session(refresh_token)
    if session is None or session.expires_at <= utcnow():
        raise _unauthorized()

    if session.revoked_at is not None or not await claim_session(session):
        await revoke_family(session.family_id)
        log_auth_event("refresh_reuse", str(session.user_id), ip)
        raise _unauthorized()

    user = await User.get(session.user_id)
    if user is None or user.status != "active":
        log_auth_event("refresh_inactive", str(session.user_id), ip)
        raise _unauthorized()

    new_refresh_token = await create_session(user.id, session.family_id)
    set_auth_cookies(response, create_access_token(str(user.id)), new_refresh_token)
    log_auth_event("refresh", str(user.id), ip)
    return to_user_out(user)


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    refresh_token: str | None = Cookie(default=None),
) -> Response:
    """Revokes the current session and clears the auth cookies.

    Output: 204 No Content. The access token stays valid until it expires (15 minutes).
    """
    if refresh_token:
        session = await find_session(refresh_token)
        if session is not None:
            await revoke_session(session.id)
            log_auth_event("logout", str(session.user_id), client_ip(request))

    response = Response(status_code=204)
    clear_auth_cookies(response)
    return response


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> UserOut:
    """Returns the signed-in user.

    Output: the user.
    Errors: 401 when not signed in.
    """
    return to_user_out(user)


@router.post("/verify-email", response_model=OkOut)
async def verify_email(request: Request, payload: TokenIn) -> OkOut:
    """Marks the account's email as verified using a single-use link token.

    Input: token from the verification email.
    Output: {"ok": true}.
    Errors: 400 when the token is unknown, expired, or already used.
    """
    user_id = await consume_auth_token(payload.token, "verify_email")
    user = await User.get(user_id) if user_id else None
    if user is None or user.status != "active":
        raise _invalid_link()

    user.email_verified = True
    user.updated_at = utcnow()
    await user.save()
    log_auth_event("email_verified", str(user.id), client_ip(request))
    return OkOut()


@router.post("/resend-verification", response_model=OkOut)
@limiter.limit(RESEND_LIMIT)
async def resend_verification(
    request: Request, payload: EmailIn, background_tasks: BackgroundTasks
) -> OkOut:
    """Emails a new verification link when the account exists and is not yet verified.

    Input: email.
    Output: {"ok": true} whether or not an email is sent.
    Errors: 429 when rate limited.
    """
    background_tasks.add_task(_send_verification_if_unverified, payload.email)
    return OkOut()


@router.post("/forgot-password", response_model=OkOut)
@limiter.limit(FORGOT_LIMIT)
async def forgot_password(
    request: Request, payload: EmailIn, background_tasks: BackgroundTasks
) -> OkOut:
    """Emails a password reset link when an active account exists.

    Input: email.
    Output: {"ok": true} whether or not an email is sent.
    Errors: 429 when rate limited.
    """
    background_tasks.add_task(_send_reset_if_account_exists, payload.email)
    return OkOut()


@router.post("/reset-password", response_model=OkOut)
async def reset_password(request: Request, payload: ResetPasswordIn) -> OkOut:
    """Sets a new password using a single-use reset token and signs out all sessions.

    Input: token from the reset email and the new password (8 to 256 characters).
    Output: {"ok": true}. Clears lockout state.
    Errors: 400 when the token is unknown, expired, or already used.
    """
    user_id = await consume_auth_token(payload.token, "reset_password")
    user = await User.get(user_id) if user_id else None
    if user is None or user.status != "active":
        raise _invalid_link()

    await store_password(user, payload.password)
    await revoke_user_sessions(user.id)
    log_auth_event("password_reset", str(user.id), client_ip(request))
    return OkOut()


@router.post("/change-password", status_code=204)
async def change_password(
    payload: ChangePasswordIn,
    request: Request,
    refresh_token: str | None = Cookie(default=None),
    user: User = Depends(get_current_user),
) -> Response:
    """Changes the password and signs out every other session.

    Input: current_password and new_password (8 to 256 characters). The refresh cookie
    identifies the current session, so it must be sent with the request.
    Output: 204 No Content. The current session stays signed in. If the refresh cookie
    is missing, all sessions are revoked.
    Errors: 400 when the current password is wrong or the account has no password.
    401 when not signed in.
    """
    identity = await AuthIdentity.find_one(
        AuthIdentity.user_id == user.id, AuthIdentity.provider == "password"
    )
    if identity is None or identity.password_hash is None:
        raise HTTPException(status_code=400, detail="This account has no password set")
    if not verify_password(identity.password_hash, payload.current_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")

    await store_password(user, payload.new_password)
    current = await find_session(refresh_token) if refresh_token else None
    await revoke_user_sessions(user.id, except_session_id=current.id if current else None)
    log_auth_event("password_changed", str(user.id), client_ip(request))
    return Response(status_code=204)
