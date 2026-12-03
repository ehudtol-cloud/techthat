"""Seed script: sample categories, apps, and optional seed user accounts.
Idempotent (upserts by slug and email). Seed accounts are read from SEED_ADMIN_* and
SEED_USER_* settings; accounts with an empty email or a password under 8 characters are skipped.

Run from the backend folder:  python -m scripts.seed
"""

import asyncio
from typing import TypeVar

from beanie import Document

from app.config import get_settings
from app.db import init_db
from app.models.app_doc import AppDoc, Link, Pricing, Vibe
from app.models.category import Category
from app.models.user import User
from app.schemas.common import Image, LocalizedStr, Screenshot
from app.services.links import derive_platforms
from app.services.passwords import store_password

D = TypeVar("D", bound=Document)

CATEGORIES = [
    dict(slug="games", name=LocalizedStr(en="Games", he="משחקים"), icon="🎮", order=1),
    dict(slug="productivity", name=LocalizedStr(en="Productivity", he="ניהול משאבים"), icon="📋", order=2),
    dict(slug="communication", name=LocalizedStr(en="Communication", he="תקשורת"), icon="💬", order=3),
    dict(slug="information", name=LocalizedStr(en="Information", he="ניהול מידע"), icon="📚", order=4),
]

async def upsert_by_slug(model: type[D], data: dict, *, overwrite: bool) -> D:
    """Insert the document, or return the existing one (updated in place when `overwrite`)."""
    existing = await model.find_one(model.slug == data["slug"])
    if existing:
        if overwrite:
            for k, v in data.items():
                setattr(existing, k, v)
            await existing.save()
        return existing
    doc = model(**data)
    await doc.insert()
    return doc


async def upsert_category(data: dict) -> Category:
    return await upsert_by_slug(Category, data, overwrite=True)


async def upsert_app(data: dict) -> AppDoc:
    data = {**data, "platforms": derive_platforms(data["links"])}
    return await upsert_by_slug(AppDoc, data, overwrite=False)


async def upsert_seed_user(email: str, password: str, *, is_admin: bool) -> User:
    """Creates a verified user with a password, or updates the role of an existing one.

    Input: email, password (used only when the user is created), is_admin.
    Output: the User. The password of an existing user is not changed.
    """
    normalized = email.strip().lower()
    user = await User.find_one(User.email == normalized)
    if user is None:
        user = User(email=normalized, is_admin=is_admin, email_verified=True)
        await user.insert()
        await store_password(user, password)
    else:
        user.is_admin = is_admin
        user.email_verified = True
        await user.save()
    return user


def seed_accounts() -> list[tuple[str, str, bool]]:
    """Returns (email, password, is_admin) for each seed account configured in the environment."""
    settings = get_settings()
    return [
        (settings.seed_admin_email, settings.seed_admin_password, True),
        (settings.seed_user_email, settings.seed_user_password, False),
    ]


async def main() -> None:
    await init_db()

    cats = {d["slug"]: await upsert_category(d) for d in CATEGORIES}

    # Seed apps are owned by the seed admin. None when no admin account is seeded.
    admin_id = None
    for email, password, is_admin in seed_accounts():
        if not email or len(password) < 8:
            print("Skipped a seed account: set SEED_*_EMAIL and a SEED_*_PASSWORD of 8+ characters.")
            continue
        user = await upsert_seed_user(email, password, is_admin=is_admin)
        if is_admin:
            admin_id = user.id
        print(f"Seeded {'admin' if is_admin else 'user'} {user.email}.")

    def links(*items):
        return [Link(platform=p, url=u, verified=v) for p, u, v in items]

    apps = [
        dict(
            slug="budget-buddy",
            name=LocalizedStr(en="Budget Buddy"),
            tagline=LocalizedStr(en="Track spending with a chat", he="מעקב אחר הוצאות בצ'אט"),
            description=LocalizedStr(
                en="Chat-based expense tracking built in a weekend with Cursor.",
                he="מעקב הוצאות מבוסס צ'אט שנבנה בסוף שבוע עם Cursor.",
            ),
            logo=Image(url="https://api.dicebear.com/9.x/shapes/png?seed=budget-buddy"),
            screenshots=[
                Screenshot(url="https://placehold.co/600x1200?text=Chat", caption="Home screen", order=1),
                Screenshot(url="https://placehold.co/600x1200?text=Reports", caption="Reports", order=2),
            ],
            links=links(
                ("ios", "https://apps.apple.com/app/id123456", True),
                ("android", "https://play.google.com/store/apps/details?id=com.budgetbuddy", True),
                ("web", "https://budgetbuddy.example.com", False),
            ),
            primaryCategoryId=cats["productivity"].id,
            categoryIds=[cats["productivity"].id, cats["information"].id],
            tags=["finance", "ai", "mobile"],
            vibe=Vibe(tools=["Cursor", "Claude Code"], models=["Claude Sonnet"], db=["mongoDB"],
                      stack=["React Native", "Python"], buildTimeHours=40,
                      description="Built the MVP over one weekend."),
            pricing=Pricing(model="freemium", priceText="$4.99/mo"),
            languages=["en", "he"],
            featured=True,
        ),
        dict(
            slug="word-quest",
            name=LocalizedStr(en="Word Quest"),
            tagline=LocalizedStr(en="A daily Hebrew word puzzle", he="חידת מילים יומית בעברית"),
            description=LocalizedStr(en="Guess the word of the day. Generated puzzles, zero backend."),
            logo=Image(url="https://api.dicebear.com/9.x/shapes/png?seed=word-quest"),
            screenshots=[Screenshot(url="https://placehold.co/600x1200?text=Puzzle", order=1)],
            links=links(("web", "https://wordquest.example.com", True)),
            primaryCategoryId=cats["games"].id,
            categoryIds=[cats["games"].id],
            tags=["game", "words", "hebrew"],
            vibe=Vibe(tools=["Lovable"], models=["GPT-4o"], stack=["Next.js"], buildTimeHours=12),
            pricing=Pricing(model="free"),
            languages=["he"],
            featured=True,
        ),
        dict(
            slug="team-pulse",
            name=LocalizedStr(en="Team Pulse"),
            tagline=LocalizedStr(en="Async standups in Slack", he="סטנדאפים אסינכרוניים בסלאק"),
            description=LocalizedStr(en="Slack bot that collects daily standups and summarizes them with an LLM."),
            logo=Image(url="https://api.dicebear.com/9.x/shapes/png?seed=team-pulse"),
            links=links(("web", "https://teampulse.example.com", True)),
            primaryCategoryId=cats["communication"].id,
            categoryIds=[cats["communication"].id, cats["productivity"].id],
            tags=["slack", "remote", "teams"],
            vibe=Vibe(tools=["Cursor"], models=["Claude Sonnet", "GPT-4o"], db=["PostgreSQL"],
                      stack=["FastAPI", "Slack SDK"], buildTimeHours=30,
                      promptsUrl="https://github.com/example/prompts"),
            pricing=Pricing(model="subscription", priceText="$9/mo"),
            languages=["en"],
        ),
        dict(
            slug="recipe-box",
            name=LocalizedStr(en="Recipe Box"),
            tagline=LocalizedStr(en="Save recipes from any site", he="שמירת מתכונים מכל אתר"),
            description=LocalizedStr(en="Paste a URL, get a clean recipe card. Scraper + LLM cleanup."),
            logo=Image(url="https://api.dicebear.com/9.x/shapes/png?seed=recipe-box"),
            screenshots=[Screenshot(url="https://placehold.co/600x1200?text=Recipe", order=1)],
            links=links(
                ("android", "https://play.google.com/store/apps/details?id=com.recipebox", False),
                ("web", "https://recipebox.example.com", True),
            ),
            primaryCategoryId=cats["information"].id,
            categoryIds=[cats["information"].id],
            tags=["food", "recipes", "scraper"],
            vibe=Vibe(tools=["v0", "Claude Code"], stack=["Next.js", "Playwright"], buildTimeHours=20),
            pricing=Pricing(model="free"),
            languages=["en", "he"],
        ),
        dict(
            slug="focus-garden",
            name=LocalizedStr(en="Focus Garden"),
            tagline=LocalizedStr(en="Grow a garden by staying focused"),
            description=LocalizedStr(en="Pomodoro timer that grows a virtual garden. Built with Bolt.new."),
            logo=Image(url="https://api.dicebear.com/9.x/shapes/png?seed=focus-garden"),
            links=links(("ios", "https://apps.apple.com/app/id987654", True)),
            primaryCategoryId=cats["productivity"].id,
            categoryIds=[cats["productivity"].id],
            tags=["focus", "pomodoro", "gamification"],
            vibe=Vibe(tools=["Bolt.new"], models=["Claude Sonnet"], stack=["Expo"], buildTimeHours=8),
            pricing=Pricing(model="paid", priceText="$2.99"),
            languages=["en"],
            featured=True,
        ),
    ]

    for data in apps:
        await upsert_app({**data, "creator_id": admin_id, "owner_id": admin_id})

    print(f"Seeded {len(cats)} categories, {len(apps)} apps.")


if __name__ == "__main__":
    asyncio.run(main())
