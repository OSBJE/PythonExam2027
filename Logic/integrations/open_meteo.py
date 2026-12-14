"""Open-Meteo implementation of the weather abstractions. Free, no API key needed.

Docs: https://open-meteo.com/en/docs
"""

from collections.abc import Callable
from datetime import date, datetime, timedelta

import httpx

from Logic.errors import ExternalServiceError, ValidationError
from Logic.integrations.weather_provider import Geocoder, Place, WeatherObservation, WeatherProvider

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

HOURLY_FIELDS = "temperature_2m,wind_speed_10m,wind_direction_10m,cloud_cover,weather_code"
# The archive (ERA5) lags a few days behind; the forecast API covers recent days and ~16 ahead.
ARCHIVE_LAG_DAYS = 5
FORECAST_HORIZON_DAYS = 15
# Jump time is not logged, so we report the weather at local noon.
REPORT_HOUR = 12

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def describe_weather_code(code: int | None) -> str | None:
    if code is None:
        return None
    return WMO_CODES.get(code, f"Weather code {code}")


def _get_json(client: httpx.Client, url: str, params: dict) -> dict:
    try:
        response = client.get(url, params=params)
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise ExternalServiceError(
            f"Weather service answered {exc.response.status_code}"
        ) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise ExternalServiceError(f"Could not reach the weather service: {exc}") from exc


class OpenMeteoGeocoder(Geocoder):
    def __init__(self, client: httpx.Client) -> None:
        self._client = client

    def find(self, query: str) -> Place | None:
        # "Skydive Stockholm, Gryttjom" is not a place name, so also try each part on its own.
        candidates = [query.strip()] + [part.strip() for part in query.split(",")]
        seen: set[str] = set()
        for candidate in candidates:
            if not candidate or candidate.lower() in seen:
                continue
            seen.add(candidate.lower())
            data = _get_json(
                self._client,
                GEOCODING_URL,
                {"name": candidate, "count": 1, "language": "en", "format": "json"},
            )
            results = data.get("results") or []
            if results:
                hit = results[0]
                return Place(
                    name=hit["name"],
                    latitude=float(hit["latitude"]),
                    longitude=float(hit["longitude"]),
                    country=hit.get("country"),
                    region=hit.get("admin1"),
                )
        return None


class OpenMeteoWeatherProvider(WeatherProvider):
    SOURCE = "open-meteo"

    def __init__(self, client: httpx.Client, today: Callable[[], date] = date.today) -> None:
        self._client = client
        self._today = today

    def observe(self, place: Place, day: date) -> WeatherObservation:
        url = self._endpoint_for(day)
        data = _get_json(
            self._client,
            url,
            {
                "latitude": place.latitude,
                "longitude": place.longitude,
                "start_date": day.isoformat(),
                "end_date": day.isoformat(),
                "hourly": HOURLY_FIELDS,
                "timezone": "auto",
            },
        )
        return self._parse(place, day, data)

    def _endpoint_for(self, day: date) -> str:
        today = self._today()
        if day > today + timedelta(days=FORECAST_HORIZON_DAYS):
            raise ValidationError(
                f"No forecast available more than {FORECAST_HORIZON_DAYS} days ahead."
            )
        if day < today - timedelta(days=ARCHIVE_LAG_DAYS):
            return ARCHIVE_URL
        return FORECAST_URL

    def _parse(self, place: Place, day: date, data: dict) -> WeatherObservation:
        hourly = data.get("hourly") or {}
        times: list[str] = hourly.get("time") or []
        if not times:
            raise ExternalServiceError("The weather service returned no data for that day.")
        wanted = f"{day.isoformat()}T{REPORT_HOUR:02d}:00"
        index = times.index(wanted) if wanted in times else len(times) // 2

        def value(field: str):
            values = hourly.get(field) or []
            return values[index] if index < len(values) else None

        code = value("weather_code")
        direction = value("wind_direction_10m")
        cloud = value("cloud_cover")
        return WeatherObservation(
            place=place,
            observed_at=datetime.fromisoformat(times[index]),
            temperature_c=value("temperature_2m"),
            wind_speed_kmh=value("wind_speed_10m"),
            wind_direction_deg=int(direction) if direction is not None else None,
            cloud_cover_pct=int(cloud) if cloud is not None else None,
            weather_code=int(code) if code is not None else None,
            summary=describe_weather_code(int(code) if code is not None else None),
            source=self.SOURCE,
        )
