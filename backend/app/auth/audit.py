import logging

from fastapi import Request

logger = logging.getLogger("app.auth")


def client_ip(request: Request) -> str | None:
    """Returns the direct client IP of the request, or None if unknown."""
    return request.client.host if request.client else None


def log_auth_event(event: str, user_id: str | None, ip: str | None) -> None:
    """Logs an auth outcome. Never logs passwords, tokens, or hashes."""
    logger.info("event=%s user_id=%s ip=%s", event, user_id or "-", ip or "-")
