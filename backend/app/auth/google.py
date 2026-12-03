"""Google OpenID Connect client: PKCE authorization URL, code exchange, and id_token verification."""

from datetime import timedelta
from urllib.parse import urlsplit

import httpx
import jwt
from authlib.integrations.base_client import OAuthError
from authlib.integrations.httpx_client import AsyncOAuth2Client

from app.config import get_settings
from app.models.base import utcnow

GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"
GOOGLE_SCOPE = "openid email profile"
ID_TOKEN_ALGORITHM = "RS256"
STATE_ALGORITHM = "HS256"
STATE_TOKEN_TYPE = "google_state"
STATE_TTL = timedelta(minutes=10)

_discovery: dict | None = None


class GoogleAuthError(Exception):
    """Raised when a Google sign-in cannot be completed (network, token, or id_token failure)."""


def is_configured() -> bool:
    """Returns True when the Google client id and secret are set."""
    settings = get_settings()
    return bool(settings.google_client_id and settings.google_client_secret)


def safe_next_path(value: str) -> str:
    """Returns the path when it is a same-site relative path, otherwise "/".

    Input: a raw `next` value from the query string.
    Output: a relative path starting with a single "/", with no scheme, host, backslash, or control characters.
    """
    parts = urlsplit(value)
    if (
        not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or parts.scheme
        or parts.netloc
        or any(ord(char) < 32 for char in value)
    ):
        return "/"
    return value


def encode_state(payload: dict) -> str:
    """Signs the per-login state (state, nonce, code_verifier, locale, next) for the state cookie.

    Input: a dict of plain values. Output: a signed token valid for STATE_TTL.
    """
    now = utcnow()
    claims = {**payload, "typ": STATE_TOKEN_TYPE, "iat": now, "exp": now + STATE_TTL}
    return jwt.encode(claims, get_settings().jwt_secret, algorithm=STATE_ALGORITHM)


def decode_state(token: str) -> dict | None:
    """Verifies a state cookie token.

    Input: the raw cookie value (may be empty).
    Output: the payload dict, or None when the token is missing, expired, tampered, or of the wrong type.
    """
    if not token:
        return None
    try:
        claims = jwt.decode(token, get_settings().jwt_secret, algorithms=[STATE_ALGORITHM])
    except jwt.PyJWTError:
        return None
    if claims.get("typ") != STATE_TOKEN_TYPE:
        return None
    return claims


async def _get_json(url: str) -> dict:
    """Fetches a JSON document over HTTPS.

    Input: an absolute URL. Output: the parsed JSON object.
    Errors: GoogleAuthError when the request fails or the body is not JSON.
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise GoogleAuthError(f"Could not fetch {url}") from error


async def get_discovery() -> dict:
    """Returns Google's OpenID discovery document, cached for the life of the process.

    Output: dict with issuer, authorization_endpoint, token_endpoint, and jwks_uri.
    Errors: GoogleAuthError when the document cannot be fetched.
    """
    global _discovery
    if _discovery is None:
        _discovery = await _get_json(GOOGLE_DISCOVERY_URL)
    return _discovery


def _oauth_client() -> AsyncOAuth2Client:
    """Builds the Authlib client for the configured Google app. Caller must close it (async with)."""
    settings = get_settings()
    return AsyncOAuth2Client(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scope=GOOGLE_SCOPE,
        redirect_uri=settings.google_redirect_uri,
        code_challenge_method="S256",
    )


async def authorization_url(state: str, nonce: str, code_verifier: str) -> str:
    """Builds the Google consent URL with PKCE (S256) and an OIDC nonce.

    Input: the random state, nonce, and PKCE code_verifier generated for this login.
    Output: the absolute URL to redirect the browser to.
    Errors: GoogleAuthError when the discovery document cannot be fetched.
    """
    discovery = await get_discovery()
    async with _oauth_client() as client:
        url, _ = client.create_authorization_url(
            discovery["authorization_endpoint"],
            state=state,
            code_verifier=code_verifier,
            nonce=nonce,
        )
    return url


async def complete_login(code: str, code_verifier: str, nonce: str) -> dict:
    """Exchanges the authorization code for tokens and verifies the id_token.

    Input: the `code` from the callback, the PKCE code_verifier, and the expected nonce.
    Output: the verified id_token claims (sub, email, email_verified, name, picture).
    Errors: GoogleAuthError when the code exchange fails, the id_token is missing or invalid, or the nonce differs.
    """
    discovery = await get_discovery()
    try:
        async with _oauth_client() as client:
            token = await client.fetch_token(
                discovery["token_endpoint"],
                grant_type="authorization_code",
                code=code,
                code_verifier=code_verifier,
                redirect_uri=get_settings().google_redirect_uri,
            )
    except (OAuthError, httpx.HTTPError) as error:
        raise GoogleAuthError("Google token exchange failed") from error

    id_token = token.get("id_token")
    if not id_token:
        raise GoogleAuthError("Google response has no id_token")
    return await _verify_id_token(id_token, nonce, discovery)


async def _verify_id_token(id_token: str, nonce: str, discovery: dict) -> dict:
    """Checks the id_token signature (RS256 via Google JWKS), issuer, audience, expiry, and nonce.

    Input: the raw id_token, the expected nonce, and the discovery document.
    Output: the verified claims dict.
    Errors: GoogleAuthError when any check fails.
    """
    try:
        kid = jwt.get_unverified_header(id_token).get("kid")
        jwks = await _get_json(discovery["jwks_uri"])
        jwk = next((key for key in jwks.get("keys", []) if key.get("kid") == kid), None)
        if jwk is None:
            raise GoogleAuthError("Unknown Google signing key")
        claims = jwt.decode(
            id_token,
            key=jwt.PyJWK(jwk).key,
            algorithms=[ID_TOKEN_ALGORITHM],
            audience=get_settings().google_client_id,
            issuer=discovery["issuer"],
            options={"require": ["exp", "iat", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as error:
        raise GoogleAuthError("Invalid Google id_token") from error

    if claims.get("nonce") != nonce:
        raise GoogleAuthError("Google id_token nonce mismatch")
    return claims
