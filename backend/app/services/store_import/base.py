"""Shared types for store import drafts. Fetchers return an AppDraft; nothing here saves to the database."""

import re
from dataclasses import dataclass, field
from typing import Any

HEBREW_RE = re.compile(r"[\u0590-\u05FF]")
REQUEST_TIMEOUT_SECONDS = 15.0
USER_AGENT = "Mozilla/5.0 (compatible; TechthatAppLoader/1.0)"


class StoreImportError(Exception):
    """Raised when a store page cannot be read or does not contain an app listing."""


@dataclass
class AppDraft:
    """Store data collected for one app, mapped to the app schema fields.

    platform: ios | android | web. canonical_url: the link saved on the app.
    name and description: store text (may not be Hebrew; the loader reports this).
    tagline_hint: a short store line when the store has one, otherwise None.
    logo_url and screenshot_urls: hotlinked image URLs.
    developer_website: the publisher site, saved as a web link when it differs from the store link.
    price_model: free | paid. category_hint: the store genre, used to pick a category.
    languages: store language codes when known. preview: metadata shown to the user, never saved.
    warnings: issues the user must review before the app is loaded.
    """

    platform: str
    canonical_url: str
    name: str
    description: str
    tagline_hint: str | None = None
    logo_url: str | None = None
    screenshot_urls: list[str] = field(default_factory=list)
    developer_website: str | None = None
    price_model: str = "free"
    price_text: str | None = None
    category_hint: str | None = None
    languages: list[str] = field(default_factory=list)
    preview: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def has_hebrew(*texts: str | None) -> bool:
    """Returns True when any of the texts contains Hebrew characters."""
    return any(text and HEBREW_RE.search(text) for text in texts)
