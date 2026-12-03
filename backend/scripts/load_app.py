"""Loads an app from a store or website URL into the catalog through the API.

Creates the app in one run: fetches the store data, checks for duplicates, and POSTs it as pending-create.
Preview only: add --dry-run; nothing is created.

Usage (from the backend folder):
    python -m scripts.load_app <url> --overrides overrides.json
    python -m scripts.load_app <url> --overrides overrides.json --dry-run

Overrides file (JSON). sourceUrl, tagline, primaryCategorySlug are required:
    {
      "sourceUrl": "canonical_url printed by the dry run (must match the link)",
      "tagline": "Hebrew one-line summary",
      "primaryCategorySlug": "travel",
      "categorySlugs": ["travel"],
      "name": "Hebrew name (optional)",
      "description": "Hebrew description (optional)",
      "logoUrl": "https://... (optional, when the store has no logo)",
      "languages": ["he"],
      "tags": []
    }

Environment:
    LOADER_API_TOKEN  personal token from: python -m scripts.create_api_token <email> <name>
    LOADER_API_BASE   API root, default http://localhost:8000/api
"""

import argparse
import json
import os
import sys
from dataclasses import asdict
from typing import Any

import httpx

from app.services.store_import import AppDraft, StoreImportError, fetch_app_draft
from app.services.store_import.base import REQUEST_TIMEOUT_SECONDS, has_hebrew

DEFAULT_API_BASE = "http://localhost:8000/api"
REQUESTED_STATUS = "pending-create"  # admin review before the app is published
REQUIRED_OVERRIDES = ("sourceUrl", "tagline", "primaryCategorySlug")


def build_links(draft: AppDraft) -> list[dict[str, Any]]:
    """Returns the store link and, when different, the publisher website as a web link.

    Input: AppDraft. Output: list of Link dicts with verified False.
    """
    links = [{"platform": draft.platform, "url": draft.canonical_url, "verified": False}]
    if draft.developer_website and draft.platform != "web":
        links.append({"platform": "web", "url": draft.developer_website, "verified": False})
    return links


def build_payload(
    draft: AppDraft, overrides: dict[str, Any], categories: list[dict[str, Any]]
) -> dict[str, Any]:
    """Builds the AppIn request body from a draft, overrides, and the category list.

    Input: draft from the store fetcher; overrides from the JSON file; categories from GET /categories.
    Output: payload dict for POST /apps. No vibe fields are sent.
    Errors: ValueError when a required override is missing or its sourceUrl differs from the link, a category slug
        is unknown, the logo is missing, or the name or description has no Hebrew text.
    """
    missing = [key for key in REQUIRED_OVERRIDES if not overrides.get(key)]
    if missing:
        raise ValueError(f"overrides are missing: {', '.join(missing)}")
    if overrides["sourceUrl"] != draft.canonical_url:
        raise ValueError(f"overrides are for {overrides['sourceUrl']}, not {draft.canonical_url}")

    ids_by_slug = {category["slug"]: category["id"] for category in categories}
    primary_slug = overrides["primaryCategorySlug"]
    if primary_slug not in ids_by_slug:
        raise ValueError(f"unknown primaryCategorySlug: {primary_slug}")
    category_slugs = overrides.get("categorySlugs") or [primary_slug]
    unknown = [slug for slug in category_slugs if slug not in ids_by_slug]
    if unknown:
        raise ValueError(f"unknown category slugs: {', '.join(unknown)}")

    logo_url = overrides.get("logoUrl") or draft.logo_url
    if not logo_url:
        raise ValueError("the store has no logo; provide logoUrl in the overrides")

    name = overrides.get("name") or draft.name
    description = overrides.get("description") or draft.description
    if not has_hebrew(name, description):
        raise ValueError("name and description need Hebrew text; provide name and description in the overrides")

    return {
        "name": {"he": name},
        "tagline": {"he": overrides["tagline"]},
        "description": {"he": description},
        "logo": {"url": logo_url},
        "screenshots": [
            {"url": url, "order": index} for index, url in enumerate(draft.screenshot_urls)
        ],
        "links": build_links(draft),
        "primaryCategoryId": ids_by_slug[primary_slug],
        "categoryIds": [ids_by_slug[slug] for slug in category_slugs],
        "tags": overrides.get("tags", []),
        "languages": overrides.get("languages", draft.languages),
        "pricing": {"model": draft.price_model, "priceText": draft.price_text},
        "status": REQUESTED_STATUS,
    }


def find_duplicates(client: httpx.Client, canonical_url: str) -> list[dict[str, Any]]:
    """Returns existing apps (any status) that already have this link. Requires an admin token.

    Errors: httpx.HTTPStatusError when the API rejects the token.
    """
    response = client.get("/apps/admin/all", params={"url": canonical_url})
    response.raise_for_status()
    return response.json()


def fetch_categories(client: httpx.Client) -> list[dict[str, Any]]:
    """Returns the active categories (public endpoint)."""
    response = client.get("/categories", params={"locale": "he"})
    response.raise_for_status()
    return response.json()


def create_app(client: httpx.Client, payload: dict[str, Any]) -> dict[str, Any]:
    """Posts the payload to POST /apps and returns the created app.

    Errors: httpx.HTTPStatusError with the API detail for 401, 403, 409, or 422.
    """
    response = client.post("/apps", json=payload)
    response.raise_for_status()
    return response.json()


def _print_json(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _api_error(exc: httpx.HTTPStatusError) -> str:
    try:
        detail = exc.response.json().get("detail")
    except ValueError:
        detail = exc.response.text
    return f"API error {exc.response.status_code}: {detail}"


def run(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Load an app from a store or website URL.")
    parser.add_argument("url", help="App Store, Google Play, or website URL")
    parser.add_argument("--overrides", help="JSON file with the Hebrew text and category choices (required to create)")
    parser.add_argument("--dry-run", action="store_true", help="preview without creating the app")
    args = parser.parse_args(argv)

    if not args.dry_run and not args.overrides:
        print("--overrides <file> is required to create an app (or use --dry-run)", file=sys.stderr)
        return 1

    token = os.environ.get("LOADER_API_TOKEN", "").strip()
    base_url = os.environ.get("LOADER_API_BASE", DEFAULT_API_BASE).rstrip("/")
    if not args.dry_run and not token:
        print("LOADER_API_TOKEN is required to create an app", file=sys.stderr)
        return 1

    try:
        draft = fetch_app_draft(args.url)
    except StoreImportError as exc:
        print(f"Store import failed: {exc}", file=sys.stderr)
        return 1

    headers = {"X-Requested-With": "app-loader"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    client = httpx.Client(base_url=base_url, headers=headers, timeout=REQUEST_TIMEOUT_SECONDS)

    try:
        categories = fetch_categories(client)
        duplicates = find_duplicates(client, draft.canonical_url) if token else None
    except httpx.HTTPError as exc:
        print(f"Could not reach the API at {base_url}: {exc}", file=sys.stderr)
        return 1

    if duplicates:
        print(f"Already exists: {', '.join(app['slug'] for app in duplicates)}", file=sys.stderr)
        return 1
    if duplicates is None:
        print("Duplicate check skipped: LOADER_API_TOKEN is not set", file=sys.stderr)

    if args.dry_run and not args.overrides:
        print("Draft:")
        _print_json(asdict(draft))
        print("Categories (slug: name):")
        _print_json({category["slug"]: category["name"] for category in categories})
        print("Dry run. Add --overrides <file> to build the full payload.")
        return 0

    try:
        with open(args.overrides, encoding="utf-8") as handle:
            overrides = json.load(handle)
        payload = build_payload(draft, overrides, categories)
    except (OSError, ValueError) as exc:
        print(f"Cannot build payload: {exc}", file=sys.stderr)
        return 1

    if args.dry_run:
        print("Payload:")
        _print_json(payload)
        print("Dry run: nothing created.")
        return 0

    try:
        created = create_app(client, payload)
    except httpx.HTTPStatusError as exc:
        print(_api_error(exc), file=sys.stderr)
        return 1
    except httpx.HTTPError as exc:
        print(f"Could not reach the API at {base_url}: {exc}", file=sys.stderr)
        return 1

    print(f"Created app {created['slug']} with status {created['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
