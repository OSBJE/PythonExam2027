from flask import Blueprint, request

from API.auth import login_required
from API.routes import services
from API.schemas import observation_to_dict, parse_date

bp = Blueprint("weather", __name__)


@bp.get("/weather")
@login_required
def weather():
    """Preview the weather for a location and date. Nothing is saved here."""
    location = request.args.get("location", "")
    day = parse_date(request.args.get("date"), "date")
    return observation_to_dict(services().weather.lookup(location, day))
