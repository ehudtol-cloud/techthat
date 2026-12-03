"""Generic website fetcher that reads Open Graph and icon metadata from the HTML head."""

from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin

import httpx

from app.services.store_import.base import (
    REQUEST_TIMEOUT_SECONDS,
    USER_AGENT,
    AppDraft,
    StoreImportError,
)


class _HeadParser(HTMLParser):
    """Collects the first value of each meta tag, icon links, and the title text."""

    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.icons: dict[str, str] = {}
        self.title: str | None = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        values = {key: value for key, value in attrs if value is not None}
        if tag == "meta":
            key = (values.get("property") or values.get("name") or "").lower()
            content = (values.get("content") or "").strip()
            if key and content and key not in self.meta:
                self.meta[key] = content
        elif tag == "link":
            rel = (values.get("rel") or "").lower()
            href = values.get("href")
            if href and "icon" in rel:
                # Keep the first icon per rel, for example "apple-touch-icon" or "icon".
                self.icons.setdefault(rel, href)
        elif tag == "title":
            self._in_title = True
            self.title = self.title or ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title and self.title is not None:
            self.title += data


def _pick_icon(icons: dict[str, str]) -> str | None:
    """Prefers the large Apple touch icon, then any icon link."""
    for rel in ("apple-touch-icon", "apple-touch-icon-precomposed"):
        if rel in icons:
            return icons[rel]
    return next((href for rel, href in icons.items() if rel.split()[-1] == "icon"), None)


def fetch_website_draft(url: str) -> AppDraft:
    """Reads a web page's metadata and maps it to an AppDraft.

    Purpose: collect the site name, description, logo, and theme color when no store listing exists.
    Input: an http or https URL. Redirects are followed.
    Output: AppDraft with platform "web". The description may be in English and must be reviewed.
    Errors: StoreImportError when the page cannot be fetched or has no usable name.
    """
    try:
        response = httpx.get(
            url,
            timeout=REQUEST_TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise StoreImportError(f"Website fetch failed: {exc}") from exc

    parser = _HeadParser()
    parser.feed(response.text)
    meta = parser.meta
    page_url = str(response.url)

    name = meta.get("og:site_name") or meta.get("og:title") or (parser.title or "").strip()
    if not name:
        raise StoreImportError("No site name found in the page metadata")

    logo_href = meta.get("og:image") or _pick_icon(parser.icons)

    return AppDraft(
        platform="web",
        canonical_url=urldefrag(url)[0],
        name=name,
        description=meta.get("og:description") or meta.get("description") or "",
        tagline_hint=meta.get("description") or None,
        logo_url=urljoin(page_url, logo_href) if logo_href else None,
        screenshot_urls=[],
        developer_website=None,
        price_model="free",
        price_text=None,
        category_hint=None,
        languages=[],
        preview={
            "finalUrl": page_url,
            "themeColor": meta.get("theme-color"),
            "siteName": meta.get("og:site_name"),
        },
    )
