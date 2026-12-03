"""Phase 5: admin guards, pending member submissions, upload auth, and seed accounts."""

from types import SimpleNamespace

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.models.app_doc import AppDoc
from app.models.category import Category
from app.models.user import User
from app.routers import uploads as uploads_router
from scripts import seed

pytestmark = pytest.mark.anyio

ADMIN_EMAIL = "boss@example.com"  # listed in ADMIN_EMAILS by tests/conftest.py
MEMBER_EMAIL = "member@example.com"
PASSWORD = "correct-horse-battery"
APP_ID = "0123456789abcdef01234567"
PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"0" * 16

CATEGORY = {"slug": "tools", "name": {"en": "Tools"}, "icon": "", "order": 1}

# Admin-only routes: (method, url, json body).
ADMIN_ROUTES = [
    ("POST", "/api/categories", CATEGORY),
    ("GET", "/api/apps/admin/all", None),
    ("GET", "/api/apps/admin/some-app", None),
    ("PATCH", "/api/apps/some-app", {"name": {"en": "Renamed"}}),
    ("POST", "/api/apps/some-app/status?status=published", None),
    ("POST", "/api/apps/some-app/restore", None),
    ("DELETE", "/api/apps/some-app", None),
]


def _http() -> AsyncClient:
    return AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "tests"},
    )


async def _register_and_login(http: AsyncClient, email: str) -> None:
    register = await http.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert register.status_code == 201
    login = await http.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200


@pytest.fixture(autouse=True)
async def _clear_catalog(client):
    await AppDoc.delete_all()
    await Category.delete_all()


@pytest.fixture
async def admin_client(client):
    http = _http()
    await _register_and_login(http, ADMIN_EMAIL)
    yield http
    await http.aclose()


@pytest.fixture
async def member_client(client):
    http = _http()
    await _register_and_login(http, MEMBER_EMAIL)
    yield http
    await http.aclose()


@pytest.fixture
async def category_id(admin_client):
    response = await admin_client.post("/api/categories", json=CATEGORY)
    assert response.status_code == 201
    return response.json()["id"]


def _app_body(category_id: str, *, slug: str, status: str = "published") -> dict:
    return {
        "name": {"en": "My Tool"},
        "slug": slug,
        "tagline": {"en": "Does a thing"},
        "description": {"en": "A longer description"},
        "logo": {"url": "https://res.cloudinary.com/demo/image/upload/icon.png"},
        "links": [{"platform": "web", "url": "https://example.com"}],
        "primaryCategoryId": category_id,
        "status": status,
    }


async def test_admin_routes_reject_anonymous_requests(client):
    for method, url, body in ADMIN_ROUTES:
        response = await client.request(method, url, json=body)
        assert response.status_code == 401, url


async def test_admin_routes_reject_signed_in_members(client, member_client):
    for method, url, body in ADMIN_ROUTES:
        response = await member_client.request(method, url, json=body)
        assert response.status_code == 403, url


async def test_state_changing_requests_require_csrf_header():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as bare:
        response = await bare.post("/api/auth/logout")
    assert response.status_code == 403


async def test_member_submission_is_saved_as_pending(client, admin_client, member_client, category_id):
    member = await User.find_one(User.email == MEMBER_EMAIL)
    member.display_name = "Member One"
    await member.save()

    response = await member_client.post(
        "/api/apps",
        json=_app_body(category_id, slug="my-tool", status="published"),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "pending-create"
    assert body["creator"] == {"id": str(member.id), "displayName": "Member One"}

    doc = await AppDoc.find_one(AppDoc.slug == "my-tool")
    assert doc.status == "pending-create"
    assert doc.submittedBy == member.id
    assert doc.creator_id == member.id
    assert doc.owner_id == member.id


async def test_pending_apps_are_hidden_from_public_catalog(client, admin_client, member_client, category_id):
    created = await member_client.post("/api/apps", json=_app_body(category_id, slug="my-tool"))
    assert created.status_code == 201

    assert (await client.get("/api/apps")).json() == []
    assert (await client.get("/api/apps/my-tool")).status_code == 404

    admin_list = await admin_client.get("/api/apps/admin/all")
    assert [app["slug"] for app in admin_list.json()] == ["my-tool"]


async def test_admin_delete_removes_app_from_db(admin_client, category_id):
    await admin_client.post("/api/apps", json=_app_body(category_id, slug="gone-tool"))

    response = await admin_client.delete("/api/apps/gone-tool")

    assert response.status_code == 204
    assert await AppDoc.find_one(AppDoc.slug == "gone-tool") is None


async def test_admin_publish_is_public(client, admin_client, category_id):
    created = await admin_client.post("/api/apps", json=_app_body(category_id, slug="live-tool"))
    assert created.status_code == 201
    assert created.json()["status"] == "published"

    public = await client.get("/api/apps/live-tool")
    assert public.status_code == 200


async def test_admin_created_app_binds_admin_as_creator_and_owner(admin_client, category_id):
    admin = await User.find_one(User.email == ADMIN_EMAIL)
    created = await admin_client.post("/api/apps", json=_app_body(category_id, slug="admin-tool"))
    assert created.status_code == 201

    doc = await AppDoc.find_one(AppDoc.slug == "admin-tool")
    assert doc.creator_id == admin.id
    assert doc.owner_id == admin.id


async def test_member_app_limit_is_three_and_admins_are_exempt(admin_client, member_client, category_id):
    for i in range(3):
        response = await member_client.post("/api/apps", json=_app_body(category_id, slug=f"tool-{i}"))
        assert response.status_code == 201

    limited = await member_client.post("/api/apps", json=_app_body(category_id, slug="tool-3"))
    assert limited.status_code == 409
    assert limited.json()["detail"] == "App limit reached"

    for i in range(4):
        response = await admin_client.post("/api/apps", json=_app_body(category_id, slug=f"admin-{i}"))
        assert response.status_code == 201


async def test_my_apps_lists_only_owned_apps(admin_client, member_client, category_id):
    await member_client.post("/api/apps", json=_app_body(category_id, slug="mine-only"))
    await admin_client.post("/api/apps", json=_app_body(category_id, slug="not-mine"))

    response = await member_client.get("/api/apps/mine")
    assert response.status_code == 200
    assert [app["slug"] for app in response.json()] == ["mine-only"]


async def test_owner_can_update_content_but_not_status(member_client, category_id):
    await member_client.post("/api/apps", json=_app_body(category_id, slug="owned-tool"))

    response = await member_client.patch(
        "/api/apps/mine/owned-tool",
        json={"name": {"en": "Renamed"}, "status": "published", "featured": True},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"
    assert response.json()["status"] == "pending-create"
    assert response.json()["featured"] is False


async def test_owner_edit_of_published_app_sets_pending_update(client, admin_client, member_client, category_id):
    await member_client.post("/api/apps", json=_app_body(category_id, slug="live-owned"))
    await admin_client.post("/api/apps/live-owned/status?status=published")

    response = await member_client.patch("/api/apps/mine/live-owned", json={"name": {"en": "Renamed"}})

    assert response.status_code == 200
    assert response.json()["status"] == "pending-update"
    assert (await client.get("/api/apps/live-owned")).status_code == 404


async def test_owner_remove_sets_pending_delete_and_admin_can_restore(client, admin_client, member_client, category_id):
    await member_client.post("/api/apps", json=_app_body(category_id, slug="removable"))
    await admin_client.post("/api/apps/removable/status?status=published")

    removed = await member_client.delete("/api/apps/mine/removable")
    assert removed.status_code == 200
    assert removed.json()["status"] == "pending-delete"
    assert (await client.get("/api/apps/removable")).status_code == 404

    assert (await member_client.delete("/api/apps/mine/removable")).status_code == 409
    assert (await member_client.patch("/api/apps/mine/removable", json={"name": {"en": "X"}})).status_code == 409

    restored = await admin_client.post("/api/apps/removable/restore")
    assert restored.status_code == 200
    assert restored.json()["status"] == "published"
    assert (await client.get("/api/apps/removable")).status_code == 200

    assert (await admin_client.post("/api/apps/removable/restore")).status_code == 409


async def test_restoring_unapproved_app_does_not_publish_it(admin_client, member_client, category_id):
    await member_client.post("/api/apps", json=_app_body(category_id, slug="unapproved"))
    assert (await member_client.delete("/api/apps/mine/unapproved")).status_code == 200

    restored = await admin_client.post("/api/apps/unapproved/restore")
    assert restored.status_code == 200
    assert restored.json()["status"] == "pending-create"


async def test_non_owner_gets_404_for_my_app_routes(client, admin_client, member_client, category_id):
    await admin_client.post("/api/apps", json=_app_body(category_id, slug="admin-owned"))

    assert (await member_client.get("/api/apps/mine/admin-owned")).status_code == 404
    patched = await member_client.patch("/api/apps/mine/admin-owned", json={"name": {"en": "Hijacked"}})
    assert patched.status_code == 404
    assert (await member_client.delete("/api/apps/mine/admin-owned")).status_code == 404

    doc = await AppDoc.find_one(AppDoc.slug == "admin-owned")
    assert doc.name.en == "My Tool"


async def test_my_app_routes_require_sign_in(client):
    assert (await client.get("/api/apps/mine")).status_code == 401
    assert (await client.get("/api/apps/mine/some-app")).status_code == 401
    assert (await client.patch("/api/apps/mine/some-app", json={"name": {"en": "X"}})).status_code == 401
    assert (await client.delete("/api/apps/mine/some-app")).status_code == 401


async def test_upload_requires_sign_in(client):
    response = await client.post(
        "/api/uploads",
        data={"appId": APP_ID, "kind": "icons"},
        files={"file": ("icon.png", PNG_BYTES, "image/png")},
    )
    assert response.status_code == 401


async def test_signed_in_upload_returns_hosted_url(member_client, monkeypatch):
    calls = []

    def fake_upload(data: bytes, folder: str) -> dict[str, str]:
        calls.append(folder)
        return {"url": "https://res.cloudinary.com/demo/image/upload/a.png", "publicId": "a"}

    monkeypatch.setattr(uploads_router, "upload_image", fake_upload)

    response = await member_client.post(
        "/api/uploads",
        data={"appId": APP_ID, "kind": "icons"},
        files={"file": ("icon.png", PNG_BYTES, "image/png")},
    )

    assert response.status_code == 200
    assert response.json() == {"url": "https://res.cloudinary.com/demo/image/upload/a.png", "publicId": "a"}
    assert calls == [f"{APP_ID}/icons"]


async def test_seed_user_upsert_is_idempotent(client):
    first = await seed.upsert_seed_user("Seed.Admin@Example.com", PASSWORD, is_admin=True)
    second = await seed.upsert_seed_user("seed.admin@example.com", "another-password-123", is_admin=True)

    assert first.id == second.id
    assert await User.find(User.email == "seed.admin@example.com").count() == 1

    # The password is set only on creation, so the original one still works.
    login = await client.post(
        "/api/auth/login", json={"email": "seed.admin@example.com", "password": PASSWORD}
    )
    assert login.status_code == 200
    assert login.json()["is_admin"] is True


async def test_seed_accounts_are_empty_when_unset(monkeypatch):
    unset = SimpleNamespace(
        seed_admin_email="", seed_admin_password="", seed_user_email="", seed_user_password=""
    )
    monkeypatch.setattr(seed, "get_settings", lambda: unset)

    accounts = seed.seed_accounts()

    assert [is_admin for _, _, is_admin in accounts] == [True, False]
    assert all(not email for email, _, _ in accounts)
