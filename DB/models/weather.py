from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Float, ForeignKey, Integer, Unicode
from sqlalchemy.orm import Mapped, mapped_column, relationship

from DB.base import Base, utcnow

if TYPE_CHECKING:
    from DB.models.jump import Jump


class WeatherReport(Base):
    """Weather at the drop zone on the day of a jump (one per jump)."""

    __tablename__ = "weather_reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    jump_id: Mapped[int] = mapped_column(
        ForeignKey("jumps.id", ondelete="CASCADE"), unique=True
    )
    observed_at: Mapped[datetime | None] = mapped_column(DateTime)
    temperature_c: Mapped[float | None] = mapped_column(Float)
    wind_speed_kmh: Mapped[float | None] = mapped_column(Float)
    wind_direction_deg: Mapped[int | None] = mapped_column(Integer)
    cloud_cover_pct: Mapped[int | None] = mapped_column(Integer)
    weather_code: Mapped[int | None] = mapped_column(Integer)
    summary: Mapped[str | None] = mapped_column(Unicode(100))
    source: Mapped[str] = mapped_column(Unicode(50), default="open-meteo")
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    jump: Mapped[Jump] = relationship(back_populates="weather")

    def __repr__(self) -> str:
        return f"WeatherReport(jump_id={self.jump_id!r}, summary={self.summary!r})"
