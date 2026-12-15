"""Converts entities to JSON and request bodies to Logic input objects."""

from datetime import date, datetime
from typing import Any

from DB.models import Jump, JumpRating, JumpType, User, WeatherReport
from Logic.errors import ValidationError
from Logic.integrations.weather_provider import Place, WeatherObservation
from Logic.services import NewJump

# ---------- entity -> JSON ----------

#Da HTTP ikke kan transportere og JSON heller ikke kna andet end text. BLiver vi nød til at difinere hvad de forskellige text
#strings er.
def user_to_dict(user: User) -> dict[str, Any]:
    return {"id": user.id, "username": user.username, "email": user.email}

#tager en weatherReport obkect og transformere det til DB
def weather_to_dict(report: WeatherReport | None) -> dict[str, Any] | None:
    if report is None:
        return None
    return {
        "observed_at": _iso(report.observed_at),
        "temperature_c": report.temperature_c,
        "wind_speed_kmh": report.wind_speed_kmh,
        "wind_direction_deg": report.wind_direction_deg,
        "cloud_cover_pct": report.cloud_cover_pct,
        "weather_code": report.weather_code,
        "summary": report.summary,
        "source": report.source,
    }

#tager et Jump object og lave det til et JSON transfer object.
def jump_summary(jump: Jump) -> dict[str, Any]:
    return {
        "id": jump.id,
        "jump_number": jump.jump_number,
        "jump_date": jump.jump_date.isoformat(),
        "altitude_ft": jump.altitude_ft,
        "jump_type": jump.jump_type.value,
    }


def jump_detail(jump: Jump) -> dict[str, Any]:
    return {
        **jump_summary(jump),
        "location": jump.location,
        "latitude": jump.latitude,
        "longitude": jump.longitude,
        "equipment": jump.equipment,
        "description": jump.description,
        "rating": jump.rating.value if jump.rating else None,
        "weather": weather_to_dict(jump.weather),
    }


def observation_to_dict(obs: WeatherObservation) -> dict[str, Any]:
    return {
        "place": {
            "name": obs.place.name,
            "label": obs.place.label,
            "latitude": obs.place.latitude,
            "longitude": obs.place.longitude,
            "country": obs.place.country,
            "region": obs.place.region,
        },
        "observed_at": _iso(obs.observed_at),
        "temperature_c": obs.temperature_c,
        "wind_speed_kmh": obs.wind_speed_kmh,
        "wind_direction_deg": obs.wind_direction_deg,
        "cloud_cover_pct": obs.cloud_cover_pct,
        "weather_code": obs.weather_code,
        "summary": obs.summary,
        "source": obs.source,
    }


# ---------- JSON -> input objects ----------


def parse_new_jump(body: dict[str, Any]) -> NewJump:
    weather = body.get("weather")
    return NewJump(
        jump_number=_int(body, "jump_number", required=True),
        jump_date=_date(body.get("jump_date"), "jump_date") or date.today(),
        location=_str(body, "location") or "",
        jump_type=parse_jump_type(body.get("jump_type")),
        altitude_ft=_int(body, "altitude_ft"),
        equipment=_str(body, "equipment"),
        description=_str(body, "description"),
        weather=parse_observation(weather) if weather else None,
    )


def parse_jump_type(value: Any) -> JumpType:
    try:
        return JumpType(value)
    except ValueError as exc:
        options = ", ".join(t.value for t in JumpType)
        raise ValidationError(f"Jump type must be one of: {options}.") from exc


def parse_rating(value: Any) -> JumpRating | None:
    if value is None:
        return None
    try:
        return JumpRating(value)
    except ValueError as exc:
        options = ", ".join(r.value for r in JumpRating)
        raise ValidationError(f"Rating must be one of: {options}.") from exc


def parse_observation(body: dict[str, Any]) -> WeatherObservation:
    """Weather the client fetched earlier through GET /weather, sent back with the new jump."""
    try:
        place = body["place"]
        return WeatherObservation(
            place=Place(
                name=str(place["name"]),
                latitude=float(place["latitude"]),
                longitude=float(place["longitude"]),
                country=place.get("country"),
                region=place.get("region"),
            ),
            observed_at=_datetime(body.get("observed_at")),
            temperature_c=_opt_float(body.get("temperature_c")),
            wind_speed_kmh=_opt_float(body.get("wind_speed_kmh")),
            wind_direction_deg=_opt_int(body.get("wind_direction_deg")),
            cloud_cover_pct=_opt_int(body.get("cloud_cover_pct")),
            weather_code=_opt_int(body.get("weather_code")),
            summary=body.get("summary"),
            source=str(body.get("source") or "open-meteo"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValidationError("The weather data is incomplete. Fetch the weather again.") from exc


def parse_date(value: Any, field: str = "date") -> date:
    parsed = _date(value, field)
    if parsed is None:
        raise ValidationError(f"'{field}' is required (YYYY-MM-DD).")
    return parsed


# ---------- helpers ----------


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _str(body: dict[str, Any], field: str) -> str | None:
    value = body.get(field)
    return None if value is None else str(value)


def _int(body: dict[str, Any], field: str, *, required: bool = False) -> int | None:
    value = body.get(field)
    if value in (None, ""):
        if required:
            raise ValidationError(f"'{field}' is required.")
        return None
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"'{field}' must be a whole number.") from exc


def _opt_int(value: Any) -> int | None:
    return None if value is None else int(value)


def _opt_float(value: Any) -> float | None:
    return None if value is None else float(value)


def _date(value: Any, field: str) -> date | None:
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ValidationError(f"'{field}' must be a date (YYYY-MM-DD).") from exc


def _datetime(value: Any) -> datetime | None:
    return datetime.fromisoformat(value) if value else None
