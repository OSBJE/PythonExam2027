"""Flask CLI commands: `uv run flask --app API seed-demo`."""

from datetime import date, datetime, timedelta

import click
from flask import Flask

from DB.models import JumpRating, JumpType
from Logic.errors import ConflictError
from Logic.integrations.weather_provider import Place, WeatherObservation
from Logic.services import NewJump

DEMO_USERNAME = "demo"
DEMO_PASSWORD = "demo"

_DZ = Place(name="Gryttjom", latitude=60.2833, longitude=17.4333, country="Sweden")
_DEMO_JUMPS = [
    (1, 60, JumpType.BELLY, "Sabre2 170", "First solo jump after AFF.", JumpRating.HAPPY, 2),
    (2, 55, JumpType.BELLY, "Sabre2 170", "Worked on heading control.", JumpRating.NEUTRAL, 3),
    (3, 40, JumpType.FREEFLY, "Sabre2 150", "Sit-fly practice with coach.", JumpRating.HAPPY, 1),
    (4, 20, JumpType.ANGLE, "Sabre2 150", "Angle jump, lost the group.", JumpRating.SAD, 61),
    (5, 6, JumpType.WINGSUIT, "Squirrel Swift", "First wingsuit flight.", None, 0),
]

#Vi køre vores app i test miljø så den her klasse genere test miljø data.
def register_cli(app: Flask) -> None:
    @app.cli.command("seed-demo")
    def seed_demo() -> None:
        """Create the user demo/demo with a few example jumps (no network calls)."""
        container = app.extensions["services"]
        try:
            user = container.users.register(DEMO_USERNAME, DEMO_PASSWORD, "demo@example.com")
        except ConflictError:
            click.echo("Demo user already exists, nothing to do.")
            return

        for number, days_ago, jump_type, gear, text, rating, code in _DEMO_JUMPS:
            day = date.today() - timedelta(days=days_ago)
            jump = container.jumps.create_jump(
                user.id,
                NewJump(
                    jump_number=number,
                    jump_date=day,
                    location="Skydive Stockholm, Gryttjom",
                    jump_type=jump_type,
                    altitude_ft=13000,
                    equipment=gear,
                    description=text,
                    weather=WeatherObservation(
                        place=_DZ,
                        observed_at=datetime.combine(day, datetime.min.time()).replace(hour=12),
                        temperature_c=14.0 + number,
                        wind_speed_kmh=8.0 + number * 2,
                        wind_direction_deg=225,
                        cloud_cover_pct=20,
                        weather_code=code,
                        summary={
                            0: "Clear sky",
                            1: "Mainly clear",
                            2: "Partly cloudy",
                            3: "Overcast",
                            61: "Slight rain",
                        }[code],
                        source="demo",
                    ),
                ),
            )
            if rating:
                container.jumps.rate_jump(user.id, jump.id, rating)
        click.echo(f"Created user '{DEMO_USERNAME}' (password '{DEMO_PASSWORD}') with 5 jumps.")
