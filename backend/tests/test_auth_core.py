import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.user import User
from scripts.make_admin import promote

pytestmark = pytest.mark.anyio

EMAIL = "dana@example.com"
PASSWORD = "correct-horse-battery"
WRONG_PASSWORD = "wrong-password-123"


async def _register(client: AsyncClient, email: str = EMAIL):
    return await client.post("/api/auth/register", json={"email": email, "password": PASSWORD})


async def _login(client: AsyncClient, email: str = EMAIL, password: str = PASSWORD):
    return await client.post("/api/auth/login", json={"email": email, "password": password})


def _raw_client() -> AsyncClient:
    """Client with an empty cookie jar, used to replay tokens the browser no longer holds."""
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "tests"},
    )


async def test_register_creates_unverified_user_without_session(client):
    response = await _register(client, "  Dana@Example.com ")

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == EMAIL
    assert body["email_verified"] is False
    assert "password_hash" not in body
    assert client.cookies.get("access_token") is None
    assert client.cookies.get("refresh_token") is None


async def test_register_duplicate_email_conflicts(client):
    await _register(client)

    response = await _register(client, "DANA@example.com")

    assert response.status_code == 409


async def test_login_sets_cookies_and_me_returns_user(client):
    await _register(client)

    response = await _login(client)

    assert response.status_code == 200
    assert client.cookies.get("access_token")
    assert client.cookies.get("refresh_token")
    me = await client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == EMAIL


async def test_me_requires_session(client):
    response = await client.get("/api/auth/me")

    assert response.status_code == 401


async def test_login_failures_share_one_response(client):
    await _register(client)

    wrong_password = await _login(client, password=WRONG_PASSWORD)
    unknown_email = await _login(client, email="nobody@example.com")

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


async def test_account_locks_after_five_failures(client):
    await _register(client)
    for _ in range(5):
        assert (await _login(client, password=WRONG_PASSWORD)).status_code == 401

    locked = await _login(client)

    assert locked.status_code == 401
    user = await User.find_one(User.email == EMAIL)
    assert user.locked_until is not None


async def test_refresh_rotates_token(client):
    await _register(client)
    await _login(client)
    old_refresh = client.cookies.get("refresh_token")

    response = await client.post("/api/auth/refresh")

    assert response.status_code == 200
    assert client.cookies.get("refresh_token") != old_refresh


async def test_reusing_rotated_refresh_token_revokes_family(client):
    await _register(client)
    await _login(client)
    old_refresh = client.cookies.get("refresh_token")
    assert (await client.post("/api/auth/refresh")).status_code == 200
    new_refresh = client.cookies.get("refresh_token")

    async with _raw_client() as replay:
        reused = await replay.post(
            "/api/auth/refresh", headers={"Cookie": f"refresh_token={old_refresh}"}
        )
        assert reused.status_code == 401

        # The whole family is revoked, so the newest token no longer works either.
        family_check = await replay.post(
            "/api/auth/refresh", headers={"Cookie": f"refresh_token={new_refresh}"}
        )
        assert family_check.status_code == 401


async def test_logout_revokes_session_and_clears_cookies(client):
    await _register(client)
    await _login(client)
    old_refresh = client.cookies.get("refresh_token")

    response = await client.post("/api/auth/logout")

    assert response.status_code == 204
    assert client.cookies.get("refresh_token") is None
    async with _raw_client() as replay:
        reused = await replay.post(
            "/api/auth/refresh", headers={"Cookie": f"refresh_token={old_refresh}"}
        )
    assert reused.status_code == 401


async def test_state_changing_request_requires_csrf_header(client):
    response = await client.post(
        "/api/auth/login",
        json={"email": EMAIL, "password": PASSWORD},
        headers={"X-Requested-With": ""},
    )

    assert response.status_code == 403


async def test_admin_email_is_granted_admin_on_register(client):
    response = await _register(client, "boss@example.com")

    assert response.json()["is_admin"] is True


async def test_make_admin_promotes_existing_user(client):
    await _register(client)

    user = await promote(" DANA@example.com ")

    assert user.is_admin is True
    stored = await User.find_one(User.email == EMAIL)
    assert stored.is_admin is True


async def test_make_admin_unknown_email_raises(client):
    with pytest.raises(LookupError):
        await promote("missing@example.com")
