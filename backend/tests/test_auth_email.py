import re
from datetime import timedelta

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.app_doc import AppDoc
from app.models.auth_token import AuthToken
from app.models.base import utcnow
from app.models.category import Category
from app.models.user import User
from app.services import email as email_service

pytestmark = pytest.mark.anyio

EMAIL = "erin@example.com"
PASSWORD = "correct-horse-battery"
NEW_PASSWORD = "new-horse-battery-staple"
TOKEN_PATTERN = re.compile(r"token=([A-Za-z0-9_\-]+)")


class RecordingSender:
    """Stands in for the email sender so tests can read the links that would be emailed."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    async def send(self, to: str, subject: str, text: str) -> None:
        self.sent.append({"to": to, "subject": subject, "text": text})

    def last_token(self) -> str:
        return TOKEN_PATTERN.search(self.sent[-1]["text"]).group(1)


@pytest.fixture
def mailbox(monkeypatch) -> RecordingSender:
    sender = RecordingSender()
    monkeypatch.setattr(email_service, "get_email_sender", lambda: sender)
    return sender


def _second_client() -> AsyncClient:
    """Client with its own cookie jar, used to hold a second signed-in session."""
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "tests"},
    )


async def _register_and_login(client: AsyncClient) -> None:
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    await client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})


async def test_register_sends_verification_link(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})

    assert len(mailbox.sent) == 1
    assert mailbox.sent[0]["to"] == EMAIL
    assert "/en/verify-email?token=" in mailbox.sent[0]["text"]


async def test_verification_link_marks_email_verified(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})

    response = await client.post("/api/auth/verify-email", json={"token": mailbox.last_token()})

    assert response.status_code == 200
    user = await User.find_one(User.email == EMAIL)
    assert user.email_verified is True


async def test_verification_token_is_single_use(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    token = mailbox.last_token()
    assert (await client.post("/api/auth/verify-email", json={"token": token})).status_code == 200

    replay = await client.post("/api/auth/verify-email", json={"token": token})

    assert replay.status_code == 400


async def test_expired_verification_token_is_rejected(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    await AuthToken.find_all().update(
        {"$set": {"expires_at": utcnow() - timedelta(minutes=1)}}
    )

    response = await client.post("/api/auth/verify-email", json={"token": mailbox.last_token()})

    assert response.status_code == 400
    user = await User.find_one(User.email == EMAIL)
    assert user.email_verified is False


async def test_resend_verification_always_returns_ok(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    sent_before = len(mailbox.sent)

    unknown = await client.post("/api/auth/resend-verification", json={"email": "nobody@example.com"})
    known = await client.post("/api/auth/resend-verification", json={"email": EMAIL})

    assert unknown.status_code == 200
    assert known.status_code == 200
    assert len(mailbox.sent) == sent_before + 1
    assert mailbox.sent[-1]["to"] == EMAIL


async def test_resend_verification_skips_verified_accounts(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    await client.post("/api/auth/verify-email", json={"token": mailbox.last_token()})
    sent_before = len(mailbox.sent)

    response = await client.post("/api/auth/resend-verification", json={"email": EMAIL})

    assert response.status_code == 200
    assert len(mailbox.sent) == sent_before


async def test_forgot_password_always_returns_ok(client, mailbox):
    await client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD})
    sent_before = len(mailbox.sent)

    unknown = await client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    known = await client.post("/api/auth/forgot-password", json={"email": EMAIL})

    assert unknown.status_code == 200
    assert known.status_code == 200
    assert len(mailbox.sent) == sent_before + 1
    assert mailbox.sent[-1]["subject"] == "Reset your password"


async def test_reset_password_changes_password_and_revokes_sessions(client, mailbox):
    await _register_and_login(client)
    await client.post("/api/auth/forgot-password", json={"email": EMAIL})

    response = await client.post(
        "/api/auth/reset-password",
        json={"token": mailbox.last_token(), "password": NEW_PASSWORD},
    )

    assert response.status_code == 200
    # The session held by this browser was signed out by the reset.
    assert (await client.post("/api/auth/refresh")).status_code == 401
    old_login = await client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    new_login = await client.post("/api/auth/login", json={"email": EMAIL, "password": NEW_PASSWORD})
    assert old_login.status_code == 401
    assert new_login.status_code == 200


async def test_reset_token_is_single_use(client, mailbox):
    await _register_and_login(client)
    await client.post("/api/auth/forgot-password", json={"email": EMAIL})
    token = mailbox.last_token()
    assert (
        await client.post("/api/auth/reset-password", json={"token": token, "password": NEW_PASSWORD})
    ).status_code == 200

    replay = await client.post(
        "/api/auth/reset-password", json={"token": token, "password": "another-password-1"}
    )

    assert replay.status_code == 400


async def test_reset_clears_lockout(client, mailbox):
    await _register_and_login(client)
    await client.post("/api/auth/forgot-password", json={"email": EMAIL})
    user = await User.find_one(User.email == EMAIL)
    user.failed_login_attempts = 5
    user.locked_until = utcnow() + timedelta(minutes=10)
    await user.save()

    await client.post(
        "/api/auth/reset-password",
        json={"token": mailbox.last_token(), "password": NEW_PASSWORD},
    )

    response = await client.post("/api/auth/login", json={"email": EMAIL, "password": NEW_PASSWORD})
    assert response.status_code == 200


async def test_change_password_keeps_current_session_and_revokes_others(client):
    await _register_and_login(client)
    other = _second_client()
    async with other:
        await other.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})

        response = await client.post(
            "/api/auth/change-password",
            json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        )

        assert response.status_code == 204
        assert (await other.post("/api/auth/refresh")).status_code == 401
        assert (await client.post("/api/auth/refresh")).status_code == 200


async def test_change_password_rejects_wrong_current_password(client):
    await _register_and_login(client)

    response = await client.post(
        "/api/auth/change-password",
        json={"current_password": "wrong-password-123", "new_password": NEW_PASSWORD},
    )

    assert response.status_code == 400
    still_works = await client.post("/api/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert still_works.status_code == 200


async def test_change_password_requires_session(client):
    response = await client.post(
        "/api/auth/change-password",
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )

    assert response.status_code == 401


async def test_patch_me_updates_profile_fields(client):
    await _register_and_login(client)

    response = await client.patch(
        "/api/users/me",
        json={"display_name": "  Erin  ", "preferred_locale": "he", "avatar_url": "https://img.example.com/a.png"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["display_name"] == "Erin"
    assert body["preferred_locale"] == "he"
    assert body["avatar_url"] == "https://img.example.com/a.png"


async def test_patch_me_clears_avatar_with_empty_string(client):
    await _register_and_login(client)
    await client.patch("/api/users/me", json={"avatar_url": "https://img.example.com/a.png"})

    response = await client.patch("/api/users/me", json={"avatar_url": ""})

    assert response.status_code == 200
    assert response.json()["avatar_url"] is None


async def test_patch_me_rejects_invalid_avatar_url(client):
    await _register_and_login(client)

    response = await client.patch("/api/users/me", json={"avatar_url": "ftp://example.com/a.png"})

    assert response.status_code == 422


async def test_email_flow_endpoints_are_rate_limited(client, mailbox):
    statuses = [
        (await client.post("/api/auth/forgot-password", json={"email": EMAIL})).status_code
        for _ in range(6)
    ]

    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429


@pytest.fixture
async def category_id(client):
    await AppDoc.delete_all()
    await Category.delete_all()
    category = await Category(slug="tools", name={"en": "Tools"}).insert()
    return str(category.id)


def _app_body(category_id: str) -> dict:
    return {
        "name": {"en": "My Tool"},
        "slug": "my-tool",
        "tagline": {"en": "Does a thing"},
        "description": {"en": "A longer description"},
        "logo": {"url": "https://res.cloudinary.com/demo/image/upload/icon.png"},
        "links": [{"platform": "web", "url": "https://example.com"}],
        "primaryCategoryId": category_id,
        "status": "published",
    }


async def _age_account(hours: int) -> None:
    user = await User.find_one(User.email == EMAIL)
    user.created_at = utcnow() - timedelta(hours=hours)
    await user.save()


async def test_unverified_user_can_add_app_within_24_hours(client, category_id):
    await _register_and_login(client)

    response = await client.post("/api/apps", json=_app_body(category_id))

    assert response.status_code == 201


async def test_unverified_user_cannot_add_app_after_24_hours(client, category_id):
    await _register_and_login(client)
    await _age_account(hours=25)

    response = await client.post("/api/apps", json=_app_body(category_id))

    assert response.status_code == 403
    assert await AppDoc.count() == 0


async def test_verified_user_can_add_app_after_24_hours(client, mailbox, category_id):
    await _register_and_login(client)
    await _age_account(hours=25)
    await client.post("/api/auth/verify-email", json={"token": mailbox.last_token()})

    response = await client.post("/api/apps", json=_app_body(category_id))

    assert response.status_code == 201
