"""Google sign-in endpoints: GET /api/auth/google/login and /api/auth/google/callback."""

import hmac
from typing import Literal

from fastapi import APIRouter, Cookie, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from pymongo.errors import DuplicateKeyError

from app.auth import google as google_oauth
from app.auth.audit import client_ip, log_auth_event
from app.auth.cookies import (
    GOOGLE_STATE_COOKIE,
    clear_google_state_cookie,
    set_auth_cookies,
    set_google_state_cookie,
)
from app.auth.security import create_access_token, new_opaque_token
from app.auth.sessions import create_session
from app.config import get_settings
from app.models.base import utcnow
from app.services.google_accounts import GoogleLoginRefused, resolve_google_user

router = APIRouter(prefix="/auth/google", tags=["auth"])

GOOGLE_FAILED = "google_failed"


def _login_error_redirect(locale: str, code: str) -> RedirectResponse:
    """Sends the browser to the frontend login page with an error code. Clears the state cookie.

    Input: the locale for the page and an error code. Output: 302 redirect.
    """
    response = RedirectResponse(
        f"{get_settings().frontend_base_url}/{locale}/login?error={code}",
        status_code=302,
    )
    clear_google_state_cookie(response)
    return response


@router.get("/login")
async def google_login(
    locale: Literal["en", "he"] = "en",
    next_path: str = Query("/", alias="next"),
) -> RedirectResponse:
    """Starts Google sign-in with PKCE and an OIDC nonce.

    Input: `locale` ("en" or "he") and `next`, a same-site relative path to return to after sign-in.
    Output: 302 redirect to Google. Sets a 10-minute signed state cookie scoped to the Google endpoints.
    Errors: 503 when the Google client is not configured. 502 when Google's discovery document is unreachable.
    """
    if not google_oauth.is_configured():
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")

    state = new_opaque_token()
    nonce = new_opaque_token()
    code_verifier = new_opaque_token()
    try:
        url = await google_oauth.authorization_url(
            state=state, nonce=nonce, code_verifier=code_verifier
        )
    except google_oauth.GoogleAuthError as error:
        raise HTTPException(status_code=502, detail="Google is unavailable") from error

    response = RedirectResponse(url, status_code=302)
    set_google_state_cookie(
        response,
        google_oauth.encode_state(
            {
                "state": state,
                "nonce": nonce,
                "code_verifier": code_verifier,
                "locale": locale,
                "next": google_oauth.safe_next_path(next_path),
            }
        ),
    )
    return response


@router.get("/callback")
async def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    google_oauth_state: str | None = Cookie(default=None, alias=GOOGLE_STATE_COOKIE),
) -> RedirectResponse:
    """Completes Google sign-in: checks state, exchanges the code, resolves the account, and starts a session.

    Input: `code` and `state` from Google's redirect, and the signed state cookie.
    Output: 302 redirect to `{FRONTEND_BASE_URL}/{locale}{next}` with auth cookies set on success.
    On failure: 302 redirect to `{FRONTEND_BASE_URL}/{locale}/login?error=...` with codes
    "google_failed", "google_unverified_email", or "account_unavailable". Never raises for user-facing failures.
    """
    payload = google_oauth.decode_state(google_oauth_state or "")
    locale = payload["locale"] if payload else "en"
    ip = client_ip(request)

    if (
        payload is None
        or error
        or not code
        or not state
        or not hmac.compare_digest(state, payload["state"])
    ):
        log_auth_event("google_login_failed", None, ip)
        return _login_error_redirect(locale, GOOGLE_FAILED)

    try:
        claims = await google_oauth.complete_login(
            code=code,
            code_verifier=payload["code_verifier"],
            nonce=payload["nonce"],
        )
        user = await resolve_google_user(claims, preferred_locale=locale)
    except (google_oauth.GoogleAuthError, DuplicateKeyError):
        log_auth_event("google_login_failed", None, ip)
        return _login_error_redirect(locale, GOOGLE_FAILED)
    except GoogleLoginRefused as refused:
        log_auth_event("google_login_refused", None, ip)
        return _login_error_redirect(locale, refused.code)

    user.last_login_at = utcnow()
    await user.save()
    refresh_token = await create_session(user.id)

    response = RedirectResponse(
        f"{get_settings().frontend_base_url}/{locale}{google_oauth.safe_next_path(payload['next'])}",
        status_code=302,
    )
    set_auth_cookies(response, create_access_token(str(user.id)), refresh_token)
    clear_google_state_cookie(response)
    log_auth_event("google_login", str(user.id), ip)
    return response
