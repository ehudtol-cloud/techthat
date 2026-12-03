from fastapi import Request

SUPPORTED = ("en", "he")
DEFAULT = "en"


def resolve_locale(request: Request, locale: str | None) -> str:
    if locale in SUPPORTED:
        return locale
    accept = request.headers.get("accept-language", "")
    for part in accept.split(","):
        code = part.split(";")[0].strip().lower()
        if code.startswith("he"):
            return "he"
    return DEFAULT


def resolve(localized, locale: str) -> str:
    """Resolve a LocalizedStr (or plain str) to a single string.

    Falls back to English, then to any available locale.
    """
    if isinstance(localized, str):
        return localized
    if localized is None:
        return ""
    value = getattr(localized, locale, None)
    if value:
        return value
    fallback = getattr(localized, "en", None)
    if fallback:
        return fallback
    for v in (getattr(localized, "model_extra", None) or {}).values():
        if isinstance(v, str) and v.strip():
            return v
    return ""
