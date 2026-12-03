from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient

from app.config import get_settings
from app.models.api_token import ApiToken
from app.models.app_doc import AppDoc
from app.models.auth_identity import AuthIdentity
from app.models.auth_token import AuthToken
from app.models.category import Category
from app.models.session import AuthSession
from app.models.user import User


async def init_db() -> None:
    settings = get_settings()
    # tz_aware so stored datetimes compare with the timezone-aware utcnow()
    client = AsyncIOMotorClient(settings.mongo_uri, tz_aware=True)
    await init_beanie(
        database=client[settings.mongo_db_name],
        document_models=[
            Category,
            AppDoc,
            User,
            AuthIdentity,
            AuthSession,
            AuthToken,
            ApiToken,
        ],
    )
