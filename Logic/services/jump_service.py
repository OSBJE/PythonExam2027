from dataclasses import dataclass
from datetime import date

from DB.models import Jump, JumpRating, JumpType, WeatherReport
from DB.repositories import JumpRepository
from Logic.errors import ConflictError, NotFoundError, ValidationError
from Logic.integrations.weather_provider import WeatherObservation


@dataclass(frozen=True)
class NewJump:
    """Everything the user enters in the "add jump" box."""

    jump_number: int
    jump_date: date
    location: str
    jump_type: JumpType
    altitude_ft: int | None = None
    equipment: str | None = None
    description: str | None = None
    weather: WeatherObservation | None = None


class JumpService:
    def __init__(self, jumps: JumpRepository) -> None:
        self._jumps = jumps

    def list_jumps(
        self, user_id: int, *, descending: bool = True, jump_number: int | None = None
    ) -> list[Jump]:
        return self._jumps.list_for_user(user_id, descending=descending, jump_number=jump_number)

    def get_jump(self, user_id: int, jump_id: int) -> Jump:
        jump = self._jumps.get_for_user(user_id, jump_id)
        if jump is None:
            raise NotFoundError("Jump not found.")
        return jump

    def latest_jump(self, user_id: int) -> Jump | None:
        return self._jumps.latest_for_user(user_id)

    def next_jump_number(self, user_id: int) -> int:
        current = self._jumps.max_jump_number(user_id)
        return (current or 0) + 1

    def create_jump(self, user_id: int, data: NewJump) -> Jump:
        if data.jump_number < 1:
            raise ValidationError("The jump number must be 1 or higher.")
        if not data.location.strip():
            raise ValidationError("Enter a location.")
        if self._jumps.number_exists(user_id, data.jump_number):
            raise ConflictError(f"You already logged jump #{data.jump_number}.")

        jump = Jump(
            user_id=user_id,
            jump_number=data.jump_number,
            jump_date=data.jump_date,
            location=data.location.strip(),
            altitude_ft=data.altitude_ft,
            equipment=data.equipment or None,
            jump_type=data.jump_type,
            description=data.description or None,
        )
        if data.weather is not None:
            jump.latitude = data.weather.place.latitude
            jump.longitude = data.weather.place.longitude
            jump.weather = self._weather_report(data.weather)
        return self._jumps.add(jump)

    def rate_jump(self, user_id: int, jump_id: int, rating: JumpRating | None) -> Jump:
        jump = self.get_jump(user_id, jump_id)
        jump.rating = rating
        return self._jumps.save(jump)

    @staticmethod
    def _weather_report(observation: WeatherObservation) -> WeatherReport:
        return WeatherReport(
            observed_at=observation.observed_at,
            temperature_c=observation.temperature_c,
            wind_speed_kmh=observation.wind_speed_kmh,
            wind_direction_deg=observation.wind_direction_deg,
            cloud_cover_pct=observation.cloud_cover_pct,
            weather_code=observation.weather_code,
            summary=observation.summary,
            source=observation.source,
        )
