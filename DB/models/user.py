from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, LargeBinary, Unicode
from sqlalchemy.orm import Mapped, mapped_column, relationship

from DB.base import Base, utcnow

if TYPE_CHECKING:
    from DB.models.jump import Jump


class User(Base):
    """A skydiver with a login. Owns a logbook of jumps."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(Unicode(100), unique=True)
    password_hash: Mapped[bytes] = mapped_column(LargeBinary(64))
    password_salt: Mapped[bytes] = mapped_column(LargeBinary(16))
    email: Mapped[str | None] = mapped_column(Unicode(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    jumps: Mapped[list[Jump]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, username={self.username!r})"
