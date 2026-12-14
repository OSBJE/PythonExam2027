"""In-memory stand-ins for repositories and external services (Liskov: drop-in replacements)."""

from datetime import date, datetime

from DB.models import Jump, User
from DB.repositories import JumpRepository, UserRepository
from Logic.integrations.weather_provider import (
    Geocoder,
    Place,
    WeatherObservation,
    WeatherProvider,
)


class FakeUserRepository(UserRepository):
    def __init__(self) -> None:
        self.users: dict[int, User] = {}

    def get_by_id(self, user_id: int) -> User | None:
        return self.users.get(user_id)

    def get_by_username(self, username: str) -> User | None:
        return next((u for u in self.users.values() if u.username == username), None)

    def add(self, user: User) -> User:
        user.id = len(self.users) + 1
        self.users[user.id] = user
        return user

    def save(self, user: User) -> User:
        return user


class FakeJumpRepository(JumpRepository):
    def __init__(self) -> None:
        self.jumps: dict[int, Jump] = {}

    def _for_user(self, user_id: int) -> list[Jump]:
        return [j for j in self.jumps.values() if j.user_id == user_id]

    def list_for_user(
        self, user_id: int, *, descending: bool = True, jump_number: int | None = None
    ) -> list[Jump]:
        jumps = [
            j
            for j in self._for_user(user_id)
            if jump_number is None or j.jump_number == jump_number
        ]
        return sorted(jumps, key=lambda j: j.jump_number, reverse=descending)

    def get_for_user(self, user_id: int, jump_id: int) -> Jump | None:
        jump = self.jumps.get(jump_id)
        return jump if jump is not None and jump.user_id == user_id else None

    def latest_for_user(self, user_id: int) -> Jump | None:
        jumps = self.list_for_user(user_id)
        return jumps[0] if jumps else None

    def max_jump_number(self, user_id: int) -> int | None:
        return max((j.jump_number for j in self._for_user(user_id)), default=None)

    def number_exists(self, user_id: int, jump_number: int) -> bool:
        return any(j.jump_number == jump_number for j in self._for_user(user_id))

    def add(self, jump: Jump) -> Jump:
        jump.id = len(self.jumps) + 1
        self.jumps[jump.id] = jump
        return jump

    def save(self, jump: Jump) -> Jump:
        return jump


STOCKHOLM = Place(name="Stockholm", latitude=59.33, longitude=18.07, country="Sweden")


class FakeGeocoder(Geocoder):
    def __init__(self, places: dict[str, Place] | None = None) -> None:
        self.places = places if places is not None else {"stockholm": STOCKHOLM}

    def find(self, query: str) -> Place | None:
        return self.places.get(query.strip().lower())


class FakeWeatherProvider(WeatherProvider):
    def __init__(self) -> None:
        self.calls: list[tuple[Place, date]] = []

    def observe(self, place: Place, day: date) -> WeatherObservation:
        self.calls.append((place, day))
        return make_observation(place, day)


def make_observation(place: Place = STOCKHOLM, day: date = date(2026, 6, 1)) -> WeatherObservation:
    return WeatherObservation(
        place=place,
        observed_at=datetime(day.year, day.month, day.day, 12),
        temperature_c=18.5,
        wind_speed_kmh=12.0,
        wind_direction_deg=225,
        cloud_cover_pct=25,
        weather_code=1,
        summary="Mainly clear",
        source="fake",
    )
