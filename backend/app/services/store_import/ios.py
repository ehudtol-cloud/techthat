"""Apple App Store fetcher using the public iTunes Lookup API (no key required)."""

import re
from urllib.parse import urlparse

import httpx

from app.services.store_import.base import REQUEST_TIMEOUT_SECONDS, AppDraft, StoreImportError

ITUNES_LOOKUP_URL = "https://itunes.apple.com/lookup"
APP_ID_RE = re.compile(r"/id(\d+)")
COUNTRY_RE = re.compile(r"^/([a-z]{2})/")


def fetch_ios_draft(url: str) -> AppDraft:
    """Reads an App Store listing and maps it to an AppDraft.

    Purpose: collect name, description, icon, screenshots, price, and genre for the loader.
    Input: an apps.apple.com URL whose path contains /id<digits>, for example
        https://apps.apple.com/il/app/name/id6828148819.
    Output: AppDraft with platform "ios". The tagline is always None because the lookup has no subtitle.
    Errors: StoreImportError when the id is missing, the lookup fails, or no app matches the id.
    """
    parsed = urlparse(url)
    id_match = APP_ID_RE.search(parsed.path)
    if id_match is None:
        raise StoreImportError("App Store URL has no /id<digits> segment")
    app_id = id_match.group(1)

    country_match = COUNTRY_RE.match(parsed.path)
    country = country_match.group(1) if country_match else "il"

    try:
        response = httpx.get(
            ITUNES_LOOKUP_URL,
            params={"id": app_id, "country": country},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        results = response.json().get("results", [])
    except (httpx.HTTPError, ValueError) as exc:
        raise StoreImportError(f"App Store lookup failed: {exc}") from exc

    if not results:
        raise StoreImportError(f"No App Store app found for id {app_id} in country {country}")

    item = results[0]
    price = float(item.get("price") or 0)
    # trackViewUrl carries tracking parameters; the saved link keeps only the path.
    canonical_url = (item.get("trackViewUrl") or url).split("?")[0]

    return AppDraft(
        platform="ios",
        canonical_url=canonical_url,
        name=item.get("trackName") or "",
        description=item.get("description") or "",
        tagline_hint=None,
        logo_url=item.get("artworkUrl512") or item.get("artworkUrl100"),
        screenshot_urls=list(item.get("screenshotUrls") or item.get("ipadScreenshotUrls") or []),
        developer_website=item.get("sellerUrl"),
        price_model="free" if price == 0 else "paid",
        price_text=None if price == 0 else item.get("formattedPrice"),
        category_hint=item.get("primaryGenreName"),
        languages=[code.lower() for code in item.get("languageCodesISO2A") or []],
        preview={
            "version": item.get("version"),
            "rating": item.get("averageUserRating"),
            "ratingCount": item.get("userRatingCount"),
            "ageRating": item.get("contentAdvisoryRating"),
            "seller": item.get("sellerName"),
            "bundleId": item.get("bundleId"),
            "minOS": item.get("minimumOsVersion"),
            "currentVersionReleased": item.get("currentVersionReleaseDate"),
        },
    )
