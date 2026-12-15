"""Entities: every table has exactly one matching class here."""

from DB.models.jump import Jump, JumpRating, JumpType
from DB.models.user import User
from DB.models.weather import WeatherReport

__all__ = ["Jump", "JumpRating", "JumpType", "User", "WeatherReport"]


#Det her skalber vores DAtabase object som er Jump, User, weather