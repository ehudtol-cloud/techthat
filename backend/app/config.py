from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root .env (two levels up from this file) is the canonical env file;
# a backend-local .env can override it.
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(str(ROOT_ENV), ".env"), extra="ignore")

    # Environment / secrets
    app_env: str = "development"
    jwt_secret: str = "change-me"
    access_token_ttl_min: int = 15
    refresh_token_ttl_days: int = 30
    # Unset means Secure cookies outside development
    cookie_secure: bool | None = None

    # Auth: the Google redirect goes through the Next.js origin so cookies stay same-origin
    frontend_base_url: str = "http://localhost:3000"
    admin_emails: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:3000/api/auth/google/callback"

    # SMTP: an empty SMTP_HOST logs emails to the console instead
    smtp_host: str = ""
    smtp_port: int = 1025
    smtp_user: str = Field(default="", validation_alias=AliasChoices("SMTP_USER", "SYSTEM_EMAIL"))
    smtp_password: str = Field(
        default="", validation_alias=AliasChoices("SMTP_PASSWORD", "SYSTEM_EMAIL_PASSWORD")
    )
    smtp_starttls: bool | None = None  # unset: STARTTLS is used on port 587
    smtp_from: str = ""  # unset: the SMTP login address is used

    # Address that receives contact form messages
    contact_email: str = "ehudtol@gmail.com"

    # MongoDB (variable names match the root .env)
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "vibedir"

    # Cloudinary image uploads (files are stored under <app id>/<kind>)
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    cloudinary_upload_base_folder: str = "vibedir"

    cors_origins: str = "http://localhost:3000"

    # Optional accounts created by `python -m scripts.seed`; leave empty to skip
    seed_admin_email: str = ""
    seed_admin_password: str = ""
    seed_user_email: str = ""
    seed_user_password: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def admin_email_set(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}

    @property
    def use_secure_cookies(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.app_env != "development"

    @property
    def smtp_use_starttls(self) -> bool:
        if self.smtp_starttls is not None:
            return self.smtp_starttls
        return self.smtp_port == 587


@lru_cache
def get_settings() -> Settings:
    return Settings()
