"""Composition root: the only place where concrete classes are created and wired together."""

from dataclasses import dataclass

import httpx
from sqlalchemy.orm import Session

from DB.repositories import SqlJumpRepository, SqlUserRepository
from Logic.integrations.open_meteo import OpenMeteoGeocoder, OpenMeteoWeatherProvider
from Logic.security import PasswordHasher
from Logic.services import JumpService, ShareService, UserService, WeatherService


@dataclass(frozen=True)
class ServiceContainer:
    users: UserService
    jumps: JumpService
    weather: WeatherService
    share: ShareService


def build_container(session: Session) -> ServiceContainer:
    http = httpx.Client(timeout=10.0, headers={"User-Agent": "skydive-logbook/0.1"})
    return ServiceContainer(
        users=UserService(SqlUserRepository(session), PasswordHasher()),
        jumps=JumpService(SqlJumpRepository(session)),
        weather=WeatherService(OpenMeteoGeocoder(http), OpenMeteoWeatherProvider(http)),
        share=ShareService(),
    )
