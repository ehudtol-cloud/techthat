from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field

# Plain format check. Avoids the email-validator dependency.
EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def _normalize_email(value: Any) -> Any:
    return value.strip().lower() if isinstance(value, str) else value


Email = Annotated[
    str,
    BeforeValidator(_normalize_email),
    Field(min_length=3, max_length=254, pattern=EMAIL_PATTERN),
]


class RegisterIn(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=256)
    preferred_locale: Literal["en", "he"] = "en"


class LoginIn(BaseModel):
    email: Email
    password: str = Field(min_length=1, max_length=256)


class EmailIn(BaseModel):
    email: Email


class TokenIn(BaseModel):
    token: str = Field(min_length=1, max_length=256)


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    password: str = Field(min_length=8, max_length=256)


class OkOut(BaseModel):
    ok: bool = True
