from pydantic import BaseModel, model_validator


class LocalizedStr(BaseModel, extra="allow"):
    """Localized strings keyed by locale code. At least one locale must have a
    non-empty value; any locale keys are accepted (en, he, es, ...)."""

    @model_validator(mode="before")
    @classmethod
    def drop_empty_locales(cls, data):
        if isinstance(data, dict):
            return {
                k: v
                for k, v in data.items()
                if v is not None and (not isinstance(v, str) or v.strip())
            }
        return data

    @model_validator(mode="after")
    def require_at_least_one_locale(self):
        values = list((self.model_extra or {}).values())
        if not any(isinstance(v, str) and v.strip() for v in values):
            raise ValueError("At least one localized value is required")
        return self


class Image(BaseModel):
    url: str
    publicId: str | None = None
    alt: str | None = None


class Screenshot(BaseModel):
    url: str
    publicId: str | None = None
    caption: str | None = None
    order: int = 0
