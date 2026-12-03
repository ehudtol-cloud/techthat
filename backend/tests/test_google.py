import json
import time
from urllib.parse import parse_qs, urlsplit

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import AsyncClient

from app.auth import google as google_oauth
from app.auth.google import GoogleAuthError, safe_next_path
from app.config import get_settings
from app.models.auth_identity import AuthIdentity
from app.models.session import AuthSession
from app.models.user import User

pytestmark = pytest.mark.anyio

DISCOVERY = {
    "issuer": "https://accounts.google.com",
    "authorization_endpoint": "https://accounts.google.com/o/oauth2/v2/auth",
    "token_endpoint": "https://oauth2.googleapis.com/token",
    "jwks_uri": "https://www.googleapis.com/oauth2/v3/certs",
}
GOOGLE_SUB = "1234567890"
GOOGLE_EMAIL = "dana@example.com"


@pytest.fixture(autouse=True)
def fake_discovery(monkeypatch):
    async def discovery() -> dict:
        return DISCOVERY

    monkeypatch.setattr(google_oauth, "get_discovery", discovery)


def _claims(**overrides) -> dict:
    claims = {
        "sub": GOOGLE_SUB,
        "email": GOOGLE_EMAIL,
        "email_verified": True,
        "name": "Dana Levi",
        "picture": "https://lh3.example.com/dana.png",
    }
    claims.update(overrides)
    return claims


def _mock_exchange(monkeypatch, claims: dict) -> dict:
    """Replaces the Google code exchange with fixed claims. Returns a dict that records the call arguments."""
    calls: dict = {}

    async def complete_login(code: str, code_verifier: str, nonce: str) -> dict:
        calls.update(code=code, code_verifier=code_verifier, nonce=nonce)
        return claims

    monkeypatch.setattr(google_oauth, "complete_login", complete_login)
    return calls


async def _start_login(client: AsyncClient, locale: str = "en", next_path: str = "/") -> str:
    """Runs the login step and returns the state that Google would echo back."""
    response = await client.get(
        "/api/auth/google/login", params={"locale": locale, "next": next_path}
    )
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    return query["state"][0]


async def _callback(client: AsyncClient, state: str, code: str = "auth-code"):
    return await client.get("/api/auth/google/callback", params={"code": code, "state": state})


def _error_code(response) -> str:
    return parse_qs(urlsplit(response.headers["location"]).query)["error"][0]


async def test_login_redirects_to_google_with_pkce_and_nonce(client):
    response = await client.get("/api/auth/google/login", params={"locale": "he", "next": "/apps"})

    assert response.status_code == 302
    location = urlsplit(response.headers["location"])
    query = parse_qs(location.query)
    assert f"{location.scheme}://{location.netloc}{location.path}" == DISCOVERY["authorization_endpoint"]
    assert query["client_id"] == ["test-client-id"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"][0]
    assert query["nonce"][0]
    assert query["scope"] == ["openid email profile"]
    assert "google_oauth_state" in response.headers["set-cookie"]


async def test_callback_creates_verified_user_and_session(client, monkeypatch):
    calls = _mock_exchange(monkeypatch, _claims())
    state = await _start_login(client, locale="he", next_path="/apps")

    response = await _callback(client, state)

    assert response.status_code == 302
    assert response.headers["location"] == f"{get_settings().frontend_base_url}/he/apps"
    assert client.cookies.get("access_token")
    assert client.cookies.get("refresh_token")
    assert calls["code"] == "auth-code"
    assert calls["code_verifier"] and calls["nonce"]

    user = await User.find_one(User.email == GOOGLE_EMAIL)
    assert user is not None
    assert user.email_verified is True
    assert user.is_admin is False
    assert user.preferred_locale == "he"
    assert user.display_name == "Dana Levi"
    identity = await AuthIdentity.find_one(AuthIdentity.provider == "google")
    assert identity is not None
    assert identity.user_id == user.id
    assert identity.provider_user_id == GOOGLE_SUB
    assert await AuthSession.find(AuthSession.user_id == user.id).count() == 1


async def test_new_admin_email_gets_admin_rights(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims(email="boss@example.com"))
    state = await _start_login(client)

    await _callback(client, state)

    user = await User.find_one(User.email == "boss@example.com")
    assert user is not None and user.is_admin is True


async def test_callback_links_existing_account_with_verified_google_email(client, monkeypatch):
    existing = User(email=GOOGLE_EMAIL, email_verified=False)
    await existing.insert()
    _mock_exchange(monkeypatch, _claims())
    state = await _start_login(client)

    response = await _callback(client, state)

    assert response.status_code == 302
    assert await User.find(User.email == GOOGLE_EMAIL).count() == 1
    refreshed = await User.get(existing.id)
    assert refreshed.email_verified is True
    assert await AuthIdentity.find(AuthIdentity.user_id == existing.id).count() == 1


async def test_returning_google_user_signs_in_without_new_account(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims())
    await _callback(client, await _start_login(client))
    client.cookies.clear()

    response = await _callback(client, await _start_login(client))

    assert response.status_code == 302
    assert client.cookies.get("access_token")
    assert await User.find(User.email == GOOGLE_EMAIL).count() == 1


async def test_unverified_google_email_is_refused(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims(email_verified=False))
    state = await _start_login(client)

    response = await _callback(client, state)

    assert response.status_code == 302
    assert _error_code(response) == "google_unverified_email"
    assert client.cookies.get("access_token") is None
    assert await User.find(User.email == GOOGLE_EMAIL).count() == 0


async def test_suspended_account_is_refused_and_not_linked(client, monkeypatch):
    existing = User(email=GOOGLE_EMAIL, email_verified=True, status="suspended")
    await existing.insert()
    _mock_exchange(monkeypatch, _claims())
    state = await _start_login(client)

    response = await _callback(client, state)

    assert _error_code(response) == "account_unavailable"
    assert client.cookies.get("access_token") is None
    assert await AuthIdentity.find(AuthIdentity.user_id == existing.id).count() == 0


async def test_state_mismatch_is_refused_before_token_exchange(client, monkeypatch):
    async def must_not_run(**kwargs):
        raise AssertionError("token exchange must not run when state does not match")

    monkeypatch.setattr(google_oauth, "complete_login", must_not_run)
    await _start_login(client)

    response = await _callback(client, "forged-state")

    assert _error_code(response) == "google_failed"
    assert client.cookies.get("access_token") is None


async def test_callback_without_login_cookie_is_refused(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims())

    response = await client.get(
        "/api/auth/google/callback", params={"code": "auth-code", "state": "anything"}
    )

    assert _error_code(response) == "google_failed"


async def test_google_error_param_is_refused(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims())
    state = await _start_login(client)

    response = await client.get(
        "/api/auth/google/callback", params={"error": "access_denied", "state": state}
    )

    assert _error_code(response) == "google_failed"


async def test_token_exchange_failure_is_refused(client, monkeypatch):
    async def failing(**kwargs):
        raise GoogleAuthError("boom")

    monkeypatch.setattr(google_oauth, "complete_login", failing)
    state = await _start_login(client)

    response = await _callback(client, state)

    assert _error_code(response) == "google_failed"


async def test_unsafe_next_falls_back_to_locale_root(client, monkeypatch):
    _mock_exchange(monkeypatch, _claims())
    state = await _start_login(client, next_path="https://evil.example/phish")

    response = await _callback(client, state)

    assert response.headers["location"] == f"{get_settings().frontend_base_url}/en/"


async def test_safe_next_path_accepts_only_same_site_relative_paths():
    assert safe_next_path("/apps/x?tab=1") == "/apps/x?tab=1"
    assert safe_next_path("/") == "/"
    for unsafe in ["//evil.example", "https://evil.example", "/\\evil.example", "apps", "/a\nb"]:
        assert safe_next_path(unsafe) == "/", unsafe


def _signing_key():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
    jwk["kid"] = "test-key"
    return pem, jwk


def _id_token(pem: bytes, **overrides) -> str:
    now = int(time.time())
    claims = {
        "iss": DISCOVERY["issuer"],
        "aud": "test-client-id",
        "sub": GOOGLE_SUB,
        "iat": now,
        "exp": now + 300,
        "nonce": "expected-nonce",
    }
    claims.update(overrides)
    return jwt.encode(claims, pem, algorithm="RS256", headers={"kid": "test-key"})


async def test_verify_id_token_accepts_valid_token(monkeypatch):
    pem, jwk = _signing_key()

    async def jwks(url: str) -> dict:
        return {"keys": [jwk]}

    monkeypatch.setattr(google_oauth, "_get_json", jwks)

    claims = await google_oauth._verify_id_token(_id_token(pem), "expected-nonce", DISCOVERY)

    assert claims["sub"] == GOOGLE_SUB


@pytest.mark.parametrize(
    "overrides, token_key",
    [
        ({"nonce": "other-nonce"}, None),
        ({"aud": "someone-else"}, None),
        ({"iss": "https://evil.example"}, None),
        ({"exp": int(time.time()) - 60}, None),
        ({}, "other"),
    ],
)
async def test_verify_id_token_rejects_bad_tokens(monkeypatch, overrides, token_key):
    pem, jwk = _signing_key()
    other_pem, _ = _signing_key()

    async def jwks(url: str) -> dict:
        return {"keys": [jwk]}

    monkeypatch.setattr(google_oauth, "_get_json", jwks)
    token = _id_token(other_pem if token_key == "other" else pem, **overrides)

    with pytest.raises(GoogleAuthError):
        await google_oauth._verify_id_token(token, "expected-nonce", DISCOVERY)
