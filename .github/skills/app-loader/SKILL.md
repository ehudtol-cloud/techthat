---
name: app-loader
description: Load an app from an App Store, Google Play, or website URL into TechThat as a pending app through the API. Use when the user asks to load, import, or add an app from a store or website URL.
---

# App Loader

Creates a `pending-create` app for manager review. Never publishes directly.

## Prerequisites

- Run from the `backend` folder.
- `LOADER_API_TOKEN` holds a personal token. Issue one with `python -m scripts.create_api_token <email> <name>`. The token is shown once.
- `LOADER_API_BASE` is optional. Default is `http://localhost:8000/api`.

## Workflow

1. Read `/memories/app-loader.md` for known category mappings and store quirks.
2. Draft the Hebrew name, tagline, description fixes if needed, and category choices. Save them to a new overrides JSON file with `sourceUrl` set to the `canonical_url` from the dry run. Never reuse an overrides file from another app.
3. Create the app in one command: `python -m scripts.load_app <url> --overrides overrides.json`
4. Optional preview without creating anything: add `--dry-run`.
5. Save new genre-to-category mappings, user corrections, and store quirks to `/memories/app-loader.md`.

## Rules

- Hebrew text only. The agent drafts the tagline: iOS has none, and Android `summary` is only a suggestion.
- Do not fill vibe fields (tools, models, db, stack, buildTimeHours, promptsUrl).
- Images are hotlinked from the store. Do not mirror them.
- Duplicates are detected by URL. If the app exists, stop and report it.
- The loader rejects overrides whose `sourceUrl` does not match the link, so overrides from another app cannot carry over.
- The app is created as `pending-create`, so it is never published directly.
