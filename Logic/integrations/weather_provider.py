"""Abstractions for external weather data. New sources are added as new classes (open/closed)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class Place:
    name: str
    latitude: float
    longitude: float
    country: str | None = None
    region: str | None = None

    @property
    def label(self) -> str:
        return ", ".join(part for part in (self.name, self.region, self.country) if part)


@dataclass(frozen=True)
class WeatherObservation:
    """Weather at a place on a day, as returned by a provider. Not stored until a jump is saved."""

    place: Place
    observed_at: datetime | None
    temperature_c: float | None
    wind_speed_kmh: float | None
    wind_direction_deg: int | None
    cloud_cover_pct: int | None
    weather_code: int | None
    summary: str | None
    source: str


class Geocoder(ABC):
    @abstractmethod
    def find(self, query: str) -> Place | None:
        """Best match for a place name, or None."""


class WeatherProvider(ABC):
    @abstractmethod
    def observe(self, place: Place, day: date) -> WeatherObservation:
        """Weather at the place on the given day."""
