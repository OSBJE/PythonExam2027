from datetime import date

import httpx
import pytest
import respx

from Logic.errors import ExternalServiceError, ValidationError
from Logic.integrations.open_meteo import (
    ARCHIVE_URL,
    FORECAST_URL,
    GEOCODING_URL,
    OpenMeteoGeocoder,
    OpenMeteoWeatherProvider,
)
from tests.fakes import STOCKHOLM

TODAY = date(2026, 12, 14)


def hourly_payload(day: date) -> dict:
    times = [f"{day.isoformat()}T{hour:02d}:00" for hour in range(24)]
    return {
        "hourly": {
            "time": times,
            "temperature_2m": [float(h) for h in range(24)],
            "wind_speed_10m": [10.0] * 24,
            "wind_direction_10m": [180.0] * 24,
            "cloud_cover": [50] * 24,
            "weather_code": [2] * 24,
        }
    }


@pytest.fixture
def http():
    with httpx.Client() as client:
        yield client


@respx.mock
def test_geocoder_falls_back_to_parts_of_the_name(http):
    route = respx.get(GEOCODING_URL)
    route.side_effect = [
        httpx.Response(200, json={}),  # "Skydive Stockholm, Gryttjom": no hit
        httpx.Response(200, json={}),  # "Skydive Stockholm": no hit
        httpx.Response(
            200,
            json={
                "results": [
                    {
                        "name": "Gryttjom",
                        "latitude": 60.28,
                        "longitude": 17.43,
                        "country": "Sweden",
                        "admin1": "Uppsala",
                    }
                ]
            },
        ),
    ]
    place = OpenMeteoGeocoder(http).find("Skydive Stockholm, Gryttjom")
    assert place is not None
    assert place.label == "Gryttjom, Uppsala, Sweden"
    assert route.call_count == 3


@respx.mock
def test_geocoder_returns_none_when_nothing_matches(http):
    respx.get(GEOCODING_URL).mock(return_value=httpx.Response(200, json={"results": []}))
    assert OpenMeteoGeocoder(http).find("Nowhere") is None


@respx.mock
def test_old_dates_use_the_archive_and_noon_is_picked(http):
    day = date(2026, 6, 1)
    route = respx.get(ARCHIVE_URL).mock(return_value=httpx.Response(200, json=hourly_payload(day)))
    obs = OpenMeteoWeatherProvider(http, today=lambda: TODAY).observe(STOCKHOLM, day)
    assert route.called
    assert obs.temperature_c == 12.0  # index of 12:00
    assert obs.summary == "Partly cloudy"
    assert obs.wind_direction_deg == 180


@respx.mock
def test_recent_dates_use_the_forecast_api(http):
    day = date(2026, 12, 12)
    route = respx.get(FORECAST_URL).mock(
        return_value=httpx.Response(200, json=hourly_payload(day))
    )
    OpenMeteoWeatherProvider(http, today=lambda: TODAY).observe(STOCKHOLM, day)
    assert route.called


def test_far_future_is_rejected(http):
    with pytest.raises(ValidationError):
        OpenMeteoWeatherProvider(http, today=lambda: TODAY).observe(STOCKHOLM, date(2027, 6, 1))


@respx.mock
def test_service_errors_become_external_service_errors(http):
    respx.get(ARCHIVE_URL).mock(return_value=httpx.Response(500))
    with pytest.raises(ExternalServiceError):
        OpenMeteoWeatherProvider(http, today=lambda: TODAY).observe(STOCKHOLM, date(2026, 1, 1))
