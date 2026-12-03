import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.auth.deps import require_csrf_header
from app.auth.ratelimit import limiter
from app.config import get_settings
from app.db import init_db
from app.routers import apps, auth, categories, contact, google_auth, uploads, users

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="TechThat API", lifespan=lifespan)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

csrf_guard = [Depends(require_csrf_header)]
app.include_router(auth.router, prefix="/api", dependencies=csrf_guard)
app.include_router(google_auth.router, prefix="/api", dependencies=csrf_guard)
app.include_router(categories.router, prefix="/api", dependencies=csrf_guard)
app.include_router(apps.router, prefix="/api", dependencies=csrf_guard)
app.include_router(uploads.router, prefix="/api", dependencies=csrf_guard)
app.include_router(users.router, prefix="/api", dependencies=csrf_guard)
app.include_router(contact.router, prefix="/api", dependencies=csrf_guard)


@app.get("/api/health")
async def health():
    return {"ok": True}
