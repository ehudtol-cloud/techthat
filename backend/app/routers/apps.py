import re

from beanie.odm.fields import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.auth.deps import get_current_user, require_admin
from app.models.app_doc import AppDoc, AppStatus
from app.models.base import utcnow
from app.models.category import Category
from app.models.user import User
from app.schemas.app import AppCardOut, AppCreatorOut, AppDetailOut, AppIn, AppOwnerUpdate, AppUpdate, AppUpdateBase, PendingCountOut
from app.schemas.category import to_out as category_out
from app.services.i18n import resolve, resolve_locale
from app.services.links import derive_platforms
from app.services.slugify import insert_or_conflict

router = APIRouter(prefix="/apps", tags=["apps"])

# Maximum number of apps a non-admin user may own (any status). Admins are exempt.
MAX_OWNED_APPS = 3

# Statuses that wait for an admin decision.
PENDING_STATUSES = ["pending-create", "pending-update", "pending-delete"]


async def _primary_category(app: AppDoc, locale: str):
    if not app.primaryCategoryId:
        return None
    cat = await Category.get(app.primaryCategoryId)
    return category_out(cat, locale) if cat else None


async def _ensure_category(category_id) -> None:
    if await Category.get(category_id) is None:
        raise HTTPException(status_code=422, detail="primaryCategoryId does not exist")


async def _to_card(app: AppDoc, loc: str) -> AppCardOut:
    return AppCardOut(
        id=str(app.id),
        slug=app.slug,
        name=resolve(app.name, loc),
        tagline=resolve(app.tagline, loc),
        logo=app.logo,
        platforms=app.platforms,
        status=app.status,
        primaryCategory=await _primary_category(app, loc),
        categoryIds=[str(cid) for cid in app.categoryIds],
        pricingModel=app.pricing.model,
    )


async def _creator_out(app: AppDoc) -> AppCreatorOut | None:
    """Public creator info: user id and display name only. Returns None when unset or unnamed."""
    if not app.creator_id:
        return None
    user = await User.get(app.creator_id)
    if user is None or not user.display_name:
        return None
    return AppCreatorOut(id=str(user.id), displayName=user.display_name)


async def _count_owned_apps(user_id: PydanticObjectId) -> int:
    return await AppDoc.find(AppDoc.owner_id == user_id).count()


async def _apply_update(app: AppDoc, payload: AppUpdateBase) -> None:
    """Applies the provided fields of an update payload to the app and saves it.

    Shared by the admin and owner update endpoints. Only fields present in the payload are
    changed. Admin-only fields (status, featured) are applied only when the payload model has them.
    Errors: 422 when primaryCategoryId does not exist.
    """
    data = payload.model_dump(exclude_unset=True)

    if payload.primaryCategoryId is not None:
        await _ensure_category(payload.primaryCategoryId)

    # Recompute the merged category set when either field is provided.
    primary = data.pop("primaryCategoryId", None)
    extra = data.pop("categoryIds", None)
    if primary is not None or extra is not None:
        primary_id = primary if primary is not None else app.primaryCategoryId
        extra_ids = extra if extra is not None else app.categoryIds
        app.primaryCategoryId = primary_id
        app.categoryIds = list({primary_id, *extra_ids}) if primary_id else extra_ids

    if payload.links is not None:
        app.platforms = derive_platforms(payload.links)

    # Assign typed values from the payload; model_dump would turn localized maps into plain dicts.
    for key in data:
        setattr(app, key, getattr(payload, key))

    await app.save()


async def _to_detail(app: AppDoc, loc: str) -> AppDetailOut:
    creator = await _creator_out(app)
    cats = []
    for cid in app.categoryIds:
        cat = await Category.get(cid)
        if cat:
            cats.append(category_out(cat, loc))

    return AppDetailOut(
        id=str(app.id),
        slug=app.slug,
        name=resolve(app.name, loc),
        nameLocalized=app.name,
        tagline=resolve(app.tagline, loc),
        taglineLocalized=app.tagline,
        description=resolve(app.description, loc),
        descriptionLocalized=app.description,
        logo=app.logo,
        screenshots=sorted(app.screenshots, key=lambda s: s.order),
        videoUrl=app.videoUrl,
        links=app.links,
        platforms=app.platforms,
        creator=creator,
        primaryCategory=await _primary_category(app, loc),
        categories=cats,
        tags=app.tags,
        vibe=app.vibe,
        pricing=app.pricing,
        languages=app.languages,
        targetAudience=app.targetAudience,
        featured=app.featured,
        status=app.status,
        publishedAt=str(app.publishedAt) if app.publishedAt else None,
        createdAt=app.createdAt,
        updatedAt=app.updatedAt,
    )


@router.get("", response_model=list[AppCardOut])
async def list_apps(
    request: Request,
    category: str | None = Query(default=None, description="Category slug"),
    q: str | None = Query(default=None),
    platform: str | None = Query(default=None, description="ios | android | web"),
    locale: str | None = Query(default=None),
):
    loc = resolve_locale(request, locale)
    query = AppDoc.find(AppDoc.status == "published")

    if category:
        cat = await Category.find_one(Category.slug == category)
        if cat is None:
            return []
        query = query.find({"categoryIds": {"$in": [cat.id]}})
    if platform:
        query = query.find({"platforms": {"$in": [platform]}})

    apps = await query.sort("-publishedAt").to_list()

    if q:
        rx = re.compile(re.escape(q), re.IGNORECASE)
        apps = [
            a
            for a in apps
            if any(rx.search(name) for name in a.name.model_dump().values())
            or rx.search(resolve(a.tagline, "en"))
            or rx.search(resolve(a.tagline, "he"))
        ]

    return [await _to_card(app, loc) for app in apps]


@router.get("/admin/all", response_model=list[AppCardOut], dependencies=[Depends(require_admin)])
async def admin_list_apps(
    request: Request,
    locale: str | None = Query(default=None),
    url: str | None = Query(default=None, description="Exact link URL; returns apps that have it."),
):
    """Lists apps in every status, newest first. Pass url to find duplicates of a store link.

    Input: optional exact link URL matched against each app's links.
    Output: list of AppCardOut.
    Errors: 401 when not signed in; 403 when the user is not an admin.
    """
    loc = resolve_locale(request, locale)
    query = {"links.url": url} if url else {}
    apps = await AppDoc.find(query).sort("-publishedAt").to_list()
    return [await _to_card(app, loc) for app in apps]


@router.get("/admin/pending-count", response_model=PendingCountOut, dependencies=[Depends(require_admin)])
async def admin_pending_count() -> PendingCountOut:
    """Counts apps awaiting admin review: pending-create, pending-update, and pending-delete."""
    return PendingCountOut(count=await AppDoc.find(AppDoc.status.in_(PENDING_STATUSES)).count())


@router.get("/admin/{slug}", response_model=AppDetailOut, dependencies=[Depends(require_admin)])
async def admin_get_app(slug: str, request: Request, locale: str | None = Query(default=None)):
    app = await AppDoc.find_one(AppDoc.slug == slug)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    return await _to_detail(app, resolve_locale(request, locale))


# ---- Owner (signed-in user manages apps they own) ----
# Non-owners get 404 so the existence of other users' apps is not revealed.


@router.get("/mine", response_model=list[AppCardOut])
async def list_my_apps(
    request: Request,
    locale: str | None = Query(default=None),
    user: User = Depends(get_current_user),
):
    """Lists the apps owned by the signed-in user, in any status.

    Input: optional locale.
    Output: list of app cards, newest first.
    Errors: 401 when not signed in.
    """
    loc = resolve_locale(request, locale)
    apps = await AppDoc.find(AppDoc.owner_id == user.id).sort("-id").to_list()
    return [await _to_card(app, loc) for app in apps]


@router.get("/mine/{slug}", response_model=AppDetailOut)
async def get_my_app(
    slug: str,
    request: Request,
    locale: str | None = Query(default=None),
    user: User = Depends(get_current_user),
):
    """Returns one app owned by the signed-in user, in any status.

    Input: app slug.
    Output: the app detail.
    Errors: 401 when not signed in. 404 when the app does not exist or is not owned by the user.
    """
    app = await AppDoc.find_one(AppDoc.slug == slug, AppDoc.owner_id == user.id)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    return await _to_detail(app, resolve_locale(request, locale))


@router.patch("/mine/{slug}", response_model=AppDetailOut)
async def update_my_app(
    slug: str,
    payload: AppOwnerUpdate,
    request: Request,
    locale: str | None = Query(default=None),
    user: User = Depends(get_current_user),
):
    """Updates content fields of an app owned by the signed-in user.

    Input: AppOwnerUpdate (partial). Status and featured cannot be changed by owners and are ignored.
    An approved app (any status other than pending-create) is set to pending-update until an admin
    approves it. A pending-create app keeps its status.
    Output: the updated app detail.
    Errors: 401 when not signed in. 404 when the app does not exist or is not owned by the user.
    409 when the app is pending removal. 422 when primaryCategoryId does not exist.
    """
    app = await AppDoc.find_one(AppDoc.slug == slug, AppDoc.owner_id == user.id)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    if app.status == "pending-delete":
        raise HTTPException(status_code=409, detail="App is pending removal")
    if app.status != "pending-create":
        app.status = "pending-update"
    await _apply_update(app, payload)
    return await _to_detail(app, resolve_locale(request, locale))


@router.delete("/mine/{slug}", response_model=AppDetailOut)
async def remove_my_app(
    slug: str,
    request: Request,
    locale: str | None = Query(default=None),
    user: User = Depends(get_current_user),
):
    """Requests removal of an app owned by the signed-in user. The app is not deleted: its status
    becomes pending-delete and its previous status is kept so an admin can restore it.

    Input: app slug.
    Output: the app detail with status pending-delete.
    Errors: 401 when not signed in. 404 when the app does not exist or is not owned by the user.
    409 when the app is already pending removal.
    """
    app = await AppDoc.find_one(AppDoc.slug == slug, AppDoc.owner_id == user.id)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    if app.status == "pending-delete":
        raise HTTPException(status_code=409, detail="App is already pending removal")
    app.statusBeforeDelete = app.status
    app.status = "pending-delete"
    await app.save()
    return await _to_detail(app, resolve_locale(request, locale))


@router.get("/{slug}", response_model=AppDetailOut)
async def get_app(slug: str, request: Request, locale: str | None = Query(default=None)):
    app = await AppDoc.find_one(AppDoc.slug == slug, AppDoc.status == "published")
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    return await _to_detail(app, resolve_locale(request, locale))


@router.post("", response_model=AppDetailOut, status_code=201)
async def create_app(
    payload: AppIn,
    request: Request,
    locale: str | None = Query(default=None),
    user: User = Depends(get_current_user),
):
    """Creates an app owned by the signed-in user. The user is bound as creator and owner.

    Input: AppIn payload. Non-admins are limited to MAX_OWNED_APPS owned apps (any status) and
    their app is saved as pending. Admins are exempt from the limit; their app is saved with the
    submitted status. featured is honored only for admins.
    Output: the created app.
    Errors: 401 when not signed in. 403 when the email is unverified and the 24-hour window has
    passed. 409 when the owned-app limit is reached or the id is taken. 422 when primaryCategoryId
    does not exist.
    """
    loc = resolve_locale(request, locale)

    if not user.can_create_apps(utcnow()):
        raise HTTPException(status_code=403, detail="Email verification required")
    if not user.is_admin and await _count_owned_apps(user.id) >= MAX_OWNED_APPS:
        raise HTTPException(status_code=409, detail="App limit reached")
    await _ensure_category(payload.primaryCategoryId)
    if payload.id is not None and await AppDoc.get(payload.id) is not None:
        raise HTTPException(status_code=409, detail="App id already exists")

    app_id = payload.id or PydanticObjectId()
    category_ids = list({payload.primaryCategoryId, *payload.categoryIds})
    app = AppDoc(
        **payload.model_dump(exclude={"id", "slug", "categoryIds", "status", "featured"}),
        id=app_id,
        slug=str(app_id),
        status=payload.status if user.is_admin else "pending-create",
        featured=payload.featured if user.is_admin else False,
        submittedBy=user.id,
        creator_id=user.id,
        owner_id=user.id,
        categoryIds=category_ids,
        platforms=derive_platforms(payload.links),
    )
    await insert_or_conflict(app)

    return await _to_detail(app, loc)


# ---- Admin ----


@router.patch("/{slug}", response_model=AppDetailOut, dependencies=[Depends(require_admin)])
async def update_app(
    slug: str, payload: AppUpdate, request: Request, locale: str | None = Query(default=None)
):
    app = await AppDoc.find_one(AppDoc.slug == slug)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    await _apply_update(app, payload)
    return await _to_detail(app, resolve_locale(request, locale))


@router.post("/{slug}/status", response_model=AppDetailOut, dependencies=[Depends(require_admin)])
async def set_app_status(
    slug: str,
    request: Request,
    status: AppStatus = Query(...),
    locale: str | None = Query(default=None),
):
    app = await AppDoc.find_one(AppDoc.slug == slug)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    app.status = status
    app.statusBeforeDelete = None
    await app.save()
    return await _to_detail(app, resolve_locale(request, locale))


@router.post("/{slug}/restore", response_model=AppDetailOut, dependencies=[Depends(require_admin)])
async def restore_app(slug: str, request: Request, locale: str | None = Query(default=None)):
    """Restores an app pending removal to the status it had before the removal request.
    An app with no recorded previous status is set to unlisted, so it is never published without review.

    Input: app slug.
    Output: the restored app detail.
    Errors: 401/403 for non-admin sessions. 404 when the app does not exist.
    409 when the app is not pending removal.
    """
    app = await AppDoc.find_one(AppDoc.slug == slug)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    if app.status != "pending-delete":
        raise HTTPException(status_code=409, detail="App is not pending removal")
    app.status = app.statusBeforeDelete or "unlisted"
    app.statusBeforeDelete = None
    await app.save()
    return await _to_detail(app, resolve_locale(request, locale))


@router.delete("/{slug}", status_code=204, dependencies=[Depends(require_admin)])
async def delete_app(slug: str) -> None:
    """Permanently deletes an app from the database. This cannot be undone.

    Input: app slug.
    Output: no content.
    Errors: 401/403 for non-admin sessions. 404 when the app does not exist.
    """
    app = await AppDoc.find_one(AppDoc.slug == slug)
    if app is None:
        raise HTTPException(status_code=404, detail="App not found")
    await app.delete()
