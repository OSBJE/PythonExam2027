from __future__ import annotations

import enum
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Unicode,
    UnicodeText,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from DB.base import Base, utcnow

if TYPE_CHECKING:
    from DB.models.user import User
    from DB.models.weather import WeatherReport


class JumpType(enum.StrEnum):
    FREEFLY = "FreeFly"
    BELLY = "Belly"
    WINGSUIT = "Wingsuit"
    ANGLE = "Angle"
    OTHER = "Other"


class JumpRating(enum.StrEnum):
    SAD = "Sad"
    NEUTRAL = "Neutral"
    HAPPY = "Happy"


class Jump(Base):
    """One entry in a skydiver's logbook."""

    __tablename__ = "jumps"
    __table_args__ = (UniqueConstraint("user_id", "jump_number", name="uq_jumps_user_number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    jump_number: Mapped[int] = mapped_column(Integer)
    jump_date: Mapped[date] = mapped_column(Date)
    location: Mapped[str] = mapped_column(Unicode(200))
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    altitude_ft: Mapped[int | None] = mapped_column(Integer)
    equipment: Mapped[str | None] = mapped_column(Unicode(300))
    jump_type: Mapped[JumpType] = mapped_column(
        Enum(JumpType, native_enum=False, length=20, validate_strings=True)
    )
    description: Mapped[str | None] = mapped_column(UnicodeText)
    rating: Mapped[JumpRating | None] = mapped_column(
        Enum(JumpRating, native_enum=False, length=10, validate_strings=True)
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="jumps")
    weather: Mapped[WeatherReport | None] = relationship(
        back_populates="jump",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="joined",
    )

    @property
    def has_coordinates(self) -> bool:
        return self.latitude is not None and self.longitude is not None

    def __repr__(self) -> str:
        return f"Jump(id={self.id!r}, user_id={self.user_id!r}, jump_number={self.jump_number!r})"
