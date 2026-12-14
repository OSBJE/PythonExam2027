"""Repository tests against the real SQL Server container, in a separate test database.

Skipped when the container is not reachable. Run only these with `uv run pytest -m db`.
"""

from dataclasses import replace
from datetime import date

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from DB.bootstrap import create_tables, drop_tables, ensure_database
from DB.config import DatabaseSettings
from DB.models import Jump, JumpRating, JumpType, User, WeatherReport
from DB.repositories import SqlJumpRepository, SqlUserRepository

pytestmark = pytest.mark.db
TEST_DB = "PythonExamTest"


@pytest.fixture(scope="module")
def engine():
    load_dotenv()  # DB credentials come from .env, also when only `-m db` runs
    settings = replace(DatabaseSettings.from_env(), name=TEST_DB)
    try:
        ensure_database(settings, attempts=1)
    except DBAPIError as exc:
        pytest.skip(f"SQL Server not reachable: {exc.orig}")
    engine = create_engine(settings.url())
    drop_tables(engine)
    create_tables(engine)
    yield engine
    drop_tables(engine)
    engine.dispose()


@pytest.fixture
def session(engine):
    with Session(engine) as session:
        yield session
        session.rollback()
    # Clean slate per test (cascades remove jumps and weather).
    with Session(engine) as cleanup:
        for user in cleanup.query(User).all():
            cleanup.delete(user)
        cleanup.commit()


def make_user(session, name="ola") -> User:
    return SqlUserRepository(session).add(
        User(username=name, password_hash=b"h" * 64, password_salt=b"s" * 16, email="o@x.se")
    )


def make_jump(user: User, number: int, **extra) -> Jump:
    return Jump(
        user_id=user.id,
        jump_number=number,
        jump_date=date(2026, 6, 1),
        location="Gryttjom",
        jump_type=JumpType.BELLY,
        **extra,
    )


def test_user_roundtrip(session):
    repo = SqlUserRepository(session)
    user = make_user(session, "åsa")
    assert repo.get_by_username("åsa").id == user.id
    assert repo.get_by_id(user.id).email == "o@x.se"
    assert repo.get_by_username("nobody") is None


def test_username_is_unique(session):
    make_user(session, "ola")
    with pytest.raises(IntegrityError):
        make_user(session, "ola")


def test_jump_queries(session):
    user = make_user(session)
    repo = SqlJumpRepository(session)
    for number in (3, 1, 2):
        repo.add(make_jump(user, number))
    assert [j.jump_number for j in repo.list_for_user(user.id)] == [3, 2, 1]
    assert [j.jump_number for j in repo.list_for_user(user.id, descending=False)] == [1, 2, 3]
    assert [j.jump_number for j in repo.list_for_user(user.id, jump_number=2)] == [2]
    assert repo.latest_for_user(user.id).jump_number == 3
    assert repo.max_jump_number(user.id) == 3
    assert repo.number_exists(user.id, 2)
    assert not repo.number_exists(user.id, 9)


def test_jump_with_weather_and_rating(session):
    user = make_user(session)
    repo = SqlJumpRepository(session)
    jump = make_jump(
        user,
        1,
        latitude=60.28,
        longitude=17.43,
        description="Lång beskrivning " * 100,
        weather=WeatherReport(summary="Clear sky", temperature_c=21.5, weather_code=0),
    )
    repo.add(jump)
    jump.rating = JumpRating.HAPPY
    repo.save(jump)
    session.expire_all()
    loaded = repo.get_for_user(user.id, jump.id)
    assert loaded.weather.summary == "Clear sky"
    assert loaded.rating is JumpRating.HAPPY
    assert loaded.jump_type is JumpType.BELLY
    assert repo.get_for_user(user.id + 1000, jump.id) is None


def test_jump_number_is_unique_per_user(session):
    user = make_user(session)
    repo = SqlJumpRepository(session)
    repo.add(make_jump(user, 1))
    with pytest.raises(IntegrityError):
        repo.add(make_jump(user, 1))
