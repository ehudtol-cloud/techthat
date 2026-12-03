"""Personal API tokens: Bearer auth for admin routes and the app loader."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.auth.api_tokens import create_api_token
from app.auth.security import hash_token
from app.main import app
from app.models.api_token import ApiToken
from app.models.base import utcnow
from app.models.user import User

ADMIN_EMAIL = "boss@example.com"  # listed in ADMIN_EMAILS by tests/conftest.py
MEMBER_EMAIL = "member@example.com"
PASSWORD = "correct-horse-battery"
ADMIN_LIST = "/api/apps/admin/all"


def _bare_client() -> AsyncClient:
    """Client with the CSRF header and no cookies."""
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "tests"},
    )


async def _register(http: AsyncClient, email: str) -> User:
    response = await http.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert response.status_code == 201
    return await User.find_one(User.email == email)


@pytest.mark.anyio
async def test_bearer_token_authenticates_admin_routes(client):
    admin = await _register(client, ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")

    async with _bare_client() as http:
        response = await http.get(ADMIN_LIST, headers={"Authorization": f"Bearer {raw}"})

    assert response.status_code == 200


@pytest.mark.anyio
async def test_token_is_stored_only_as_hash(client):
    admin = await _register(client, ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")

    doc = await ApiToken.find_one(ApiToken.user_id == admin.id)
    assert doc.token_hash == hash_token(raw)
    assert doc.token_hash != raw


@pytest.mark.anyio
async def test_unknown_token_is_rejected(client):
    async with _bare_client() as http:
        response = await http.get(ADMIN_LIST, headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401


@pytest.mark.anyio
async def test_revoked_token_is_rejected(client):
    admin = await _register(client, ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")
    doc = await ApiToken.find_one(ApiToken.user_id == admin.id)
    doc.revoked_at = utcnow()
    await doc.save()

    async with _bare_client() as http:
        response = await http.get(ADMIN_LIST, headers={"Authorization": f"Bearer {raw}"})

    assert response.status_code == 401


@pytest.mark.anyio
async def test_token_of_a_member_is_forbidden_from_admin_routes(client):
    member = await _register(client, MEMBER_EMAIL)
    raw = await create_api_token(member.id, "member")

    async with _bare_client() as http:
        response = await http.get(ADMIN_LIST, headers={"Authorization": f"Bearer {raw}"})

    assert response.status_code == 403


@pytest.mark.anyio
async def test_token_of_inactive_account_is_rejected(client):
    admin = await _register(client, ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")
    admin.status = "blocked"
    await admin.save()

    async with _bare_client() as http:
        response = await http.get(ADMIN_LIST, headers={"Authorization": f"Bearer {raw}"})

    assert response.status_code == 401


@pytest.mark.anyio
async def test_use_time_is_recorded(client):
    admin = await _register(client, ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")

    async with _bare_client() as http:
        await http.get(ADMIN_LIST, headers={"Authorization": f"Bearer {raw}"})

    doc = await ApiToken.find_one(ApiToken.user_id == admin.id)
    assert doc.last_used_at is not None


@pytest.mark.anyio
async def test_invalid_bearer_does_not_fall_back_to_cookie(client):
    """A present Authorization header decides the caller alone, so a valid cookie is ignored."""
    await _register(client, ADMIN_EMAIL)
    login = await client.post("/api/auth/login", json={"email": ADMIN_EMAIL, "password": PASSWORD})
    assert login.status_code == 200
    assert (await client.get(ADMIN_LIST)).status_code == 200

    response = await client.get(ADMIN_LIST, headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401
