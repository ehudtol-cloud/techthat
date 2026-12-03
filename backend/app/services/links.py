from urllib.parse import urlparse

from app.models.app_doc import Link

PLATFORM_HOSTS = {
    "ios": {"apps.apple.com"},
    "android": {"play.google.com"},
}


def derive_platforms(links: list[Link]) -> list[str]:
    """Sorted, de-duplicated platform names covered by the given links."""
    return sorted({link.platform for link in links})


def validate_platform_url(platform: str, url: str) -> None:
    """Raise ValueError if the URL host doesn't match the platform's store."""
    hosts = PLATFORM_HOSTS.get(platform)
    if hosts is None:
        return  # web links: any host allowed
    host = urlparse(url).hostname or ""
    if host not in hosts:
        allowed = ", ".join(sorted(hosts))
        raise ValueError(f"{platform} link must be on {allowed}")
