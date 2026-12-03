"""App loader: payload building, CLI guards, and API acceptance of the loader payload."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.auth.api_tokens import create_api_token
from app.main import app
from app.models.user import User
from app.services.store_import import AppDraft
from scripts.load_app import build_links, build_payload, run

ANDROID_DRAFT = AppDraft(
    platform="android",
    canonical_url="https://play.google.com/store/apps/details?id=com.example.trip",
    name="מתכנן טיולים",
    description="תכננו טיולים בקלות",
    tagline_hint="Plan trips",
    logo_url="https://play-lh.googleusercontent.com/icon.png",
    screenshot_urls=["https://play-lh.googleusercontent.com/s1.png", "https://play-lh.googleusercontent.com/s2.png"],
    developer_website="https://example.com",
    price_model="free",
    languages=["he"],
)
CATEGORIES = [{"id": "cat-travel", "slug": "travel", "name": "טיולים"}, {"id": "cat-food", "slug": "food", "name": "אוכל"}]
OVERRIDES = {"tagline": "שורה קצרה", "primaryCategorySlug": "travel"}
ADMIN_EMAIL = "boss@example.com"  # listed in ADMIN_EMAILS by tests/conftest.py
PASSWORD = "correct-horse-battery"


def test_build_links_adds_publisher_website_as_web_link():
    assert build_links(ANDROID_DRAFT) == [
        {"platform": "android", "url": ANDROID_DRAFT.canonical_url, "verified": False},
        {"platform": "web", "url": "https://example.com", "verified": False},
    ]


def test_build_links_skips_web_link_for_web_drafts():
    draft = AppDraft(platform="web", canonical_url="https://example.com", name="אתר", description="", developer_website="https://example.com")

    assert build_links(draft) == [{"platform": "web", "url": "https://example.com", "verified": False}]


def test_build_payload_maps_draft_and_overrides_to_app_in_shape():
    payload = build_payload(ANDROID_DRAFT, {**OVERRIDES, "categorySlugs": ["travel", "food"]}, CATEGORIES)

    assert payload["name"] == {"he": "מתכנן טיולים"}
    assert payload["tagline"] == {"he": "שורה קצרה"}
    assert payload["description"] == {"he": "תכננו טיולים בקלות"}
    assert payload["logo"] == {"url": ANDROID_DRAFT.logo_url}
    assert payload["screenshots"] == [
        {"url": ANDROID_DRAFT.screenshot_urls[0], "order": 0},
        {"url": ANDROID_DRAFT.screenshot_urls[1], "order": 1},
    ]
    assert payload["primaryCategoryId"] == "cat-travel"
    assert payload["categoryIds"] == ["cat-travel", "cat-food"]
    assert payload["languages"] == ["he"]
    assert payload["pricing"] == {"model": "free", "priceText": None}
    assert payload["status"] == "pending-create"
    assert "vibe" not in payload


def test_build_payload_prefers_override_text_and_logo():
    payload = build_payload(
        ANDROID_DRAFT,
        {**OVERRIDES, "name": "שם אחר", "description": "תיאור אחר", "logoUrl": "https://cdn.example.com/logo.png"},
        CATEGORIES,
    )

    assert payload["name"] == {"he": "שם אחר"}
    assert payload["description"] == {"he": "תיאור אחר"}
    assert payload["logo"] == {"url": "https://cdn.example.com/logo.png"}


def test_build_payload_requires_tagline_and_primary_category():
    with pytest.raises(ValueError, match="tagline"):
        build_payload(ANDROID_DRAFT, {"primaryCategorySlug": "travel"}, CATEGORIES)


def test_build_payload_rejects_unknown_category():
    with pytest.raises(ValueError, match="unknown primaryCategorySlug"):
        build_payload(ANDROID_DRAFT, {**OVERRIDES, "primaryCategorySlug": "missing"}, CATEGORIES)


def test_build_payload_requires_hebrew_name_and_description():
    draft = AppDraft(
        platform="ios",
        canonical_url="https://apps.apple.com/il/app/trip/id1",
        name="Trip",
        description="English only",
        logo_url="https://example.com/icon.png",
    )

    with pytest.raises(ValueError, match="Hebrew"):
        build_payload(draft, OVERRIDES, CATEGORIES)


def test_build_payload_requires_a_logo():
    draft = AppDraft(platform="web", canonical_url="https://example.com", name="אתר", description="תיאור")

    with pytest.raises(ValueError, match="logo"):
        build_payload(draft, OVERRIDES, CATEGORIES)


def test_confirm_without_token_fails_before_any_network_call(monkeypatch):
    monkeypatch.delenv("LOADER_API_TOKEN", raising=False)

    assert run(["https://apps.apple.com/il/app/trip/id1", "--confirm"]) == 1


@pytest.mark.anyio
async def test_loader_payload_is_accepted_by_api_and_saved_as_pending(client):
    await client.post("/api/auth/register", json={"email": ADMIN_EMAIL, "password": PASSWORD})
    admin = await User.find_one(User.email == ADMIN_EMAIL)
    raw = await create_api_token(admin.id, "loader")

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-Requested-With": "tests", "Authorization": f"Bearer {raw}"},
    ) as http:
        category = await http.post(
            "/api/categories",
            json={"slug": "travel", "name": {"he": "טיולים"}, "icon": "", "order": 1},
        )
        assert category.status_code == 201
        categories = (await http.get("/api/categories", params={"locale": "he"})).json()
        categories = [{"id": c["id"], "slug": c["slug"], "name": c["name"]} for c in categories]

        payload = build_payload(ANDROID_DRAFT, OVERRIDES, categories)
        created = await http.post("/api/apps", json=payload)

        assert created.status_code == 201, created.text
        body = created.json()
        assert body["status"] == "pending-create"
        assert [link["platform"] for link in body["links"]] == ["android", "web"]

        listed = (await http.get("/api/apps/admin/all", params={"url": ANDROID_DRAFT.canonical_url})).json()
        assert [item["slug"] for item in listed] == [body["slug"]]

        other = (await http.get("/api/apps/admin/all", params={"url": "https://play.google.com/store/apps/details?id=other"})).json()
        assert other == []
