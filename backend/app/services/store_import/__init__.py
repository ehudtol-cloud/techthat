"""Store import entry point: picks the fetcher from the URL host and checks the draft text."""

from urllib.parse import urlparse

from app.services.store_import.android import fetch_android_draft
from app.services.store_import.base import AppDraft, StoreImportError, has_hebrew
from app.services.store_import.ios import fetch_ios_draft
from app.services.store_import.website import fetch_website_draft

__all__ = ["AppDraft", "StoreImportError", "fetch_app_draft"]


def fetch_app_draft(url: str) -> AppDraft:
    """Reads an app from a store or website URL and returns an AppDraft.

    Purpose: one entry point for every source the app loader supports.
    Input: an http or https URL. App Store and Google Play hosts use their store fetchers;
        any other host is treated as a website.
    Output: AppDraft. A warning is added when the name and description contain no Hebrew.
    Errors: StoreImportError for an invalid URL or any fetch failure.
    """
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise StoreImportError("URL must start with http:// or https://")

    host = parsed.netloc.lower().split(":")[0]
    if host == "apps.apple.com":
        draft = fetch_ios_draft(url.strip())
    elif host == "play.google.com":
        draft = fetch_android_draft(url.strip())
    else:
        draft = fetch_website_draft(url.strip())

    if not draft.name:
        raise StoreImportError("The store listing has no app name")
    if not has_hebrew(draft.name, draft.description):
        draft.warnings.append(
            "Name and description have no Hebrew text; write the Hebrew text in the overrides file"
        )
    return draft
