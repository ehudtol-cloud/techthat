from datetime import datetime, timezone


def utcnow() -> datetime:
    """Timezone-aware UTC timestamp used as the default for document audit fields."""
    return datetime.now(timezone.utc)
