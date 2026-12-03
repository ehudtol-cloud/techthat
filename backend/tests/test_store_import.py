"""Store import fetchers. All network calls are replaced with fakes."""

import httpx
import pytest

import app.services.store_import.android as android_module
import app.services.store_import.ios as ios_module
import app.services.store_import.website as website_module
from app.services.store_import import StoreImportError, fetch_app_draft

IOS_URL = "https://apps.apple.com/il/app/%D7%A0%D7%A2%D7%A6%D7%AA%D7%99/id6828148819"
ANDROID_URL = "https://play.google.com/store/apps/details?id=com.example.trip&hl=he"
WEBSITE_URL = "https://example.com/landing#top"


class FakeResponse:
    def __init__(self, *, json_data=None, text: str = "", url: str = "https://example.com/landing"):
        self._json_data = json_data
        self.text = text
        self.url = url

    def raise_for_status(self) -> None:
        return None

    def json(self):
        return self._json_data


ITUNES_RESULT = {
    "trackId": 6828148819,
    "trackName": "נעצתי",
    "description": "אפליקציה לשמירת מקומות",
    "trackViewUrl": "https://apps.apple.com/il/app/%D7%A0%D7%A2%D7%A6%D7%AA%D7%99/id6828148819?uo=4",
    "artworkUrl512": "https://is1.mzstatic.com/icon512.png",
    "screenshotUrls": ["https://is1.mzstatic.com/s1.png", "https://is1.mzstatic.com/s2.png"],
    "sellerUrl": "https://example.co.il",
    "price": 0,
    "formattedPrice": "Free",
    "primaryGenreName": "Food & Drink",
    "languageCodesISO2A": ["HE", "EN"],
    "version": "1.2",
    "averageUserRating": 4.5,
    "userRatingCount": 12,
    "contentAdvisoryRating": "4+",
    "sellerName": "Seller Ltd",
    "bundleId": "il.example.naatzti",
    "minimumOsVersion": "16.0",
    "currentVersionReleaseDate": "2025-01-01T00:00:00Z",
}


def test_ios_draft_maps_itunes_fields(monkeypatch):
    captured = {}

    def fake_get(url, params, timeout):
        captured.update(params)
        return FakeResponse(json_data={"resultCount": 1, "results": [ITUNES_RESULT]})

    monkeypatch.setattr(ios_module.httpx, "get", fake_get)

    draft = fetch_app_draft(IOS_URL)

    assert captured == {"id": "6828148819", "country": "il"}
    assert draft.platform == "ios"
    assert draft.canonical_url == IOS_URL
    assert draft.name == "נעצתי"
    assert draft.logo_url == "https://is1.mzstatic.com/icon512.png"
    assert len(draft.screenshot_urls) == 2
    assert draft.developer_website == "https://example.co.il"
    assert draft.price_model == "free"
    assert draft.category_hint == "Food & Drink"
    assert draft.languages == ["he", "en"]
    assert draft.tagline_hint is None
    assert draft.warnings == []


def test_ios_url_without_app_id_is_rejected():
    with pytest.raises(StoreImportError, match="id"):
        fetch_app_draft("https://apps.apple.com/il/app/no-id-here")


def test_ios_lookup_without_results_is_rejected(monkeypatch):
    monkeypatch.setattr(
        ios_module.httpx, "get", lambda *a, **k: FakeResponse(json_data={"resultCount": 0, "results": []})
    )

    with pytest.raises(StoreImportError, match="No App Store app"):
        fetch_app_draft(IOS_URL)


def test_network_failure_is_reported_as_store_import_error(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(ios_module.httpx, "get", fail)

    with pytest.raises(StoreImportError, match="App Store lookup failed"):
        fetch_app_draft(IOS_URL)


def test_android_draft_maps_scraper_fields(monkeypatch):
    captured = {}

    def fake_play_app(app_id, lang, country):
        captured.update(app_id=app_id, lang=lang, country=country)
        return {
            "title": "Trip Planner",
            "description": "Plan your trips",
            "summary": "Plan trips fast",
            "icon": "https://play-lh.googleusercontent.com/icon.png",
            "screenshots": ["https://play-lh.googleusercontent.com/s1.png"],
            "developerWebsite": "https://example.com",
            "free": False,
            "price": 990000,
            "currency": "ILS",
            "genre": "Travel & Local",
            "score": 4.2,
            "ratings": 300,
            "installs": "10,000+",
            "contentRating": "Everyone",
            "developer": "Example Dev",
            "released": "Jan 1, 2024",
            "updated": 1735689600,
            "version": "3.1",
        }

    monkeypatch.setattr(android_module, "play_app", fake_play_app)

    draft = fetch_app_draft(ANDROID_URL)

    assert captured == {"app_id": "com.example.trip", "lang": "he", "country": "il"}
    assert draft.platform == "android"
    assert draft.canonical_url == "https://play.google.com/store/apps/details?id=com.example.trip"
    assert draft.tagline_hint == "Plan trips fast"
    assert draft.price_model == "paid"
    assert draft.category_hint == "Travel & Local"
    assert draft.developer_website == "https://example.com"
    assert draft.preview["installs"] == "10,000+"
    assert any("Hebrew" in warning for warning in draft.warnings)


def test_android_url_without_id_is_rejected():
    with pytest.raises(StoreImportError, match="id parameter"):
        fetch_app_draft("https://play.google.com/store/apps/details")


def test_android_scraper_failure_is_reported(monkeypatch):
    def broken(app_id, lang, country):
        raise RuntimeError("markup changed")

    monkeypatch.setattr(android_module, "play_app", broken)

    with pytest.raises(StoreImportError, match="Google Play lookup failed"):
        fetch_app_draft(ANDROID_URL)


WEBSITE_HTML = """
<html><head>
<title>Fallback title</title>
<meta property="og:site_name" content="Example Site">
<meta property="og:description" content="A site about examples">
<meta property="og:image" content="/img/card.png">
<link rel="apple-touch-icon" href="/apple-touch.png">
<meta name="theme-color" content="#ffffff">
</head><body></body></html>
"""


def test_website_draft_reads_metadata(monkeypatch):
    monkeypatch.setattr(
        website_module.httpx,
        "get",
        lambda *a, **k: FakeResponse(text=WEBSITE_HTML, url="https://example.com/landing"),
    )

    draft = fetch_app_draft(WEBSITE_URL)

    assert draft.platform == "web"
    assert draft.canonical_url == "https://example.com/landing"  # fragment removed
    assert draft.name == "Example Site"
    assert draft.description == "A site about examples"
    assert draft.logo_url == "https://example.com/img/card.png"
    assert draft.preview["themeColor"] == "#ffffff"


def test_website_falls_back_to_title_and_touch_icon(monkeypatch):
    html = "<html><head><title>Only Title</title><link rel='apple-touch-icon' href='/t.png'></head></html>"
    monkeypatch.setattr(website_module.httpx, "get", lambda *a, **k: FakeResponse(text=html))

    draft = fetch_app_draft("https://example.com/")

    assert draft.name == "Only Title"
    assert draft.logo_url == "https://example.com/t.png"


def test_website_without_name_is_rejected(monkeypatch):
    monkeypatch.setattr(website_module.httpx, "get", lambda *a, **k: FakeResponse(text="<html></html>"))

    with pytest.raises(StoreImportError, match="No site name"):
        fetch_app_draft("https://example.com/")


def test_non_http_url_is_rejected():
    with pytest.raises(StoreImportError, match="http"):
        fetch_app_draft("ftp://example.com/file")


def test_hebrew_text_present_adds_no_warning(monkeypatch):
    monkeypatch.setattr(
        website_module.httpx,
        "get",
        lambda *a, **k: FakeResponse(
            text='<html><head><meta property="og:site_name" content="אתר"></head></html>'
        ),
    )

    draft = fetch_app_draft("https://example.com/")

    assert draft.warnings == []
