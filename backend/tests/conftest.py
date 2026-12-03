import os

# Set before app.config is imported so tests never touch the development database.
os.environ["MONGO_DB_NAME"] = "vibedir_test"
os.environ["APP_ENV"] = "development"
os.environ["JWT_SECRET"] = "test-secret-not-for-production"
os.environ["ADMIN_EMAILS"] = "boss@example.com"
os.environ["SMTP_HOST"] = ""  # Tests never send real mail; the console sender is used instead.
os.environ["GOOGLE_CLIENT_ID"] = "test-client-id"
os.environ["GOOGLE_CLIENT_SECRET"] = "test-client-secret"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.auth.ratelimit import limiter  # noqa: E402
from app.db import init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.api_token import ApiToken  # noqa: E402
from app.models.auth_identity import AuthIdentity  # noqa: E402
from app.models.auth_token import AuthToken  # noqa: E402
from app.models.session import AuthSession  # noqa: E402
from app.models.user import User  # noqa: E402


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    """HTTP client bound to the app in-process, using the empty test database.

    Sends X-Requested-With by default so CSRF passes. Clears auth collections and rate limits.
    """
    await init_db()
    for model in (User, AuthIdentity, AuthSession, AuthToken, ApiToken):
        await model.delete_all()
    limiter.reset()

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-Requested-With": "tests"},
    ) as http_client:
        yield http_client
