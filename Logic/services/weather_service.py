from datetime import date

from Logic.errors import NotFoundError, ValidationError
from Logic.integrations.weather_provider import Geocoder, WeatherObservation, WeatherProvider


class WeatherService:
    """Finds the weather for a location name and a date."""

    def __init__(self, geocoder: Geocoder, provider: WeatherProvider) -> None:
        self._geocoder = geocoder
        self._provider = provider

    def lookup(self, location: str, day: date) -> WeatherObservation:
        if not location or not location.strip():
            raise ValidationError("Enter a location first.")
        place = self._geocoder.find(location)
        if place is None:
            raise NotFoundError(f"Could not find a place called '{location}'.")
        return self._provider.observe(place, day)
