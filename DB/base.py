from datetime import UTC, datetime

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base for every entity. Plain SQLAlchemy, so no Flask import is needed here."""


def utcnow() -> datetime:
    """Naive UTC timestamp (SQL Server DATETIME2 has no time zone)."""
    return datetime.now(UTC).replace(tzinfo=None)
