"""Utilitários de tempo — UTC interno, exibição convertida no frontend."""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Agora em UTC, timezone-aware."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Garante que um datetime é timezone-aware em UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
