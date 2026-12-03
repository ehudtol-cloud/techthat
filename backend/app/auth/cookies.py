from fastapi import Response

from app.config import get_settings

ACCESS_COOKIE = "access_token"
REFRESH_COOKIE = "refresh_token"
# Refresh cookie is sent only to the auth endpoints.
REFRESH_COOKIE_PATH = "/api/auth"
GOOGLE_STATE_COOKIE = "google_oauth_state"
# State cookie is sent only to the Google endpoints and lives for the duration of one sign-in.
GOOGLE_STATE_PATH = "/api/auth/google"
GOOGLE_STATE_MAX_AGE_SECONDS = 10 * 60


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Sets the HttpOnly access and refresh cookies on the response."""
    settings = get_settings()
    secure = settings.use_secure_cookies
    response.set_cookie(
        ACCESS_COOKIE,
        access_token,
        max_age=settings.access_token_ttl_min * 60,
        httponly=True,
        secure=secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=settings.refresh_token_ttl_days * 24 * 60 * 60,
        httponly=True,
        secure=secure,
        samesite="lax",
        path=REFRESH_COOKIE_PATH,
    )


def clear_auth_cookies(response: Response) -> None:
    """Expires both auth cookies on the response."""
    secure = get_settings().use_secure_cookies
    response.delete_cookie(
        ACCESS_COOKIE, path="/", httponly=True, secure=secure, samesite="lax"
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=secure,
        samesite="lax",
    )


def set_google_state_cookie(response: Response, state_token: str) -> None:
    """Sets the short-lived, HttpOnly cookie that carries the Google OAuth state."""
    response.set_cookie(
        GOOGLE_STATE_COOKIE,
        state_token,
        max_age=GOOGLE_STATE_MAX_AGE_SECONDS,
        httponly=True,
        secure=get_settings().use_secure_cookies,
        samesite="lax",
        path=GOOGLE_STATE_PATH,
    )


def clear_google_state_cookie(response: Response) -> None:
    """Expires the Google OAuth state cookie on the response."""
    response.delete_cookie(
        GOOGLE_STATE_COOKIE,
        path=GOOGLE_STATE_PATH,
        httponly=True,
        secure=get_settings().use_secure_cookies,
        samesite="lax",
    )
