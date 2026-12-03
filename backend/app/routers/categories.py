from fastapi import APIRouter, Depends, Query, Request

from app.auth.deps import require_admin
from app.models.category import CATEGORY_ACTIVE, Category
from app.schemas.category import CategoryIn, CategoryOut, to_out
from app.services.i18n import resolve_locale
from app.services.slugify import ensure_slug_available, insert_or_conflict

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
async def list_categories(request: Request, locale: str | None = Query(default=None)):
    loc = resolve_locale(request, locale)
    cats = await Category.find(Category.status == CATEGORY_ACTIVE).sort("order").to_list()
    return [to_out(c, loc) for c in cats]


@router.post("", response_model=CategoryOut, status_code=201, dependencies=[Depends(require_admin)])
async def create_category(
    payload: CategoryIn, request: Request, locale: str | None = Query(default=None)
):
    await ensure_slug_available(Category, payload.slug)
    cat = Category(**payload.model_dump())
    await insert_or_conflict(cat)
    return to_out(cat, resolve_locale(request, locale))
