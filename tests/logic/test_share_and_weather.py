from datetime import date

import pytest

from DB.models import Jump, JumpRating, JumpType, WeatherReport
from Logic.errors import NotFoundError, ValidationError
from Logic.services import ShareService, WeatherService
from tests.fakes import FakeGeocoder, FakeWeatherProvider


def test_share_text_contains_the_jump_facts():
    jump = Jump(
        jump_number=42,
        jump_date=date(2026, 6, 1),
        location="Gryttjom",
        jump_type=JumpType.FREEFLY,
        altitude_ft=13000,
        equipment="Sabre2 150",
        description="Great sit-fly.",
        rating=JumpRating.HAPPY,
        weather=WeatherReport(
            summary="Clear sky", temperature_c=20.0, wind_speed_kmh=10.0, wind_direction_deg=270
        ),
    )
    text = ShareService().format(jump)
    assert "Jump #42" in text
    assert "Monday 01 June 2026" in text
    assert "13,000 ft" in text
    assert "FreeFly" in text
    assert "Clear sky, 20.0 °C, wind 10 km/h from W" in text
    assert "😀 Happy" in text
    assert text.endswith("Great sit-fly.")


def test_share_text_without_optional_fields():
    jump = Jump(
        jump_number=1, jump_date=date(2026, 1, 1), location="X", jump_type=JumpType.OTHER
    )
    text = ShareService().format(jump)
    assert "Weather" not in text
    assert "Rating" not in text


def test_weather_lookup_geocodes_then_observes():
    provider = FakeWeatherProvider()
    service = WeatherService(FakeGeocoder(), provider)
    observation = service.lookup("Stockholm", date(2026, 6, 1))
    assert observation.place.name == "Stockholm"
    assert provider.calls[0][1] == date(2026, 6, 1)


def test_weather_lookup_unknown_place():
    service = WeatherService(FakeGeocoder({}), FakeWeatherProvider())
    with pytest.raises(NotFoundError):
        service.lookup("Atlantis", date(2026, 6, 1))


def test_weather_lookup_needs_a_location():
    service = WeatherService(FakeGeocoder(), FakeWeatherProvider())
    with pytest.raises(ValidationError):
        service.lookup("  ", date(2026, 6, 1))
