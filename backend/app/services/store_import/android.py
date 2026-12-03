"""Google Play fetcher using the google-play-scraper package (MIT, no API key)."""

from urllib.parse import parse_qs, urlparse

from google_play_scraper import app as play_app

from app.services.store_import.base import AppDraft, StoreImportError

PLAY_DETAILS_URL = "https://play.google.com/store/apps/details?id={app_id}"


def fetch_android_draft(url: str) -> AppDraft:
    """Reads a Google Play listing and maps it to an AppDraft.

    Purpose: collect title, descriptions, icon, screenshots, price, and genre for the loader.
    Input: a play.google.com URL with an id query parameter, for example
        https://play.google.com/store/apps/details?id=com.example.app.
    Output: AppDraft with platform "android". The summary becomes the tagline hint.
    Errors: StoreImportError when the id is missing or the scrape fails. The scraper can break
        when Google Play changes its markup, so any scrape error is reported as StoreImportError.
    """
    app_id = (parse_qs(urlparse(url).query).get("id") or [""])[0]
    if not app_id:
        raise StoreImportError("Google Play URL has no id parameter")

    try:
        data = play_app(app_id, lang="he", country="il")
    except Exception as exc:  # scraper and network errors vary; all are reported to the user
        raise StoreImportError(f"Google Play lookup failed: {exc}") from exc

    is_free = bool(data.get("free"))
    return AppDraft(
        platform="android",
        canonical_url=PLAY_DETAILS_URL.format(app_id=app_id),
        name=data.get("title") or "",
        description=data.get("description") or "",
        tagline_hint=data.get("summary") or None,
        logo_url=data.get("icon") or None,
        screenshot_urls=list(data.get("screenshots") or []),
        developer_website=data.get("developerWebsite") or None,
        price_model="free" if is_free else "paid",
        price_text=None,
        category_hint=data.get("genre") or None,
        languages=[],
        preview={
            "version": data.get("version"),
            "rating": data.get("score"),
            "ratings": data.get("ratings"),
            "installs": data.get("installs"),
            "contentRating": data.get("contentRating"),
            "developer": data.get("developer"),
            "released": data.get("released"),
            "updated": data.get("updated"),
            "price": data.get("price"),
            "currency": data.get("currency"),
        },
    )
