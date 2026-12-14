from datetime import date

import pytest

from DB.models import JumpRating, JumpType
from Logic.errors import ConflictError, NotFoundError, ValidationError
from Logic.services import NewJump
from tests.fakes import make_observation


def new_jump(number: int, **overrides) -> NewJump:
    values = {
        "jump_number": number,
        "jump_date": date(2026, 6, 1),
        "location": "Stockholm",
        "jump_type": JumpType.BELLY,
        "altitude_ft": 13000,
    }
    return NewJump(**{**values, **overrides})


def test_next_jump_number_starts_at_one_and_follows_the_highest(jump_service):
    assert jump_service.next_jump_number(1) == 1
    jump_service.create_jump(1, new_jump(7))
    assert jump_service.next_jump_number(1) == 8
    assert jump_service.next_jump_number(2) == 1


def test_create_jump_stores_weather_and_coordinates(jump_service):
    jump = jump_service.create_jump(1, new_jump(1, weather=make_observation()))
    assert jump.latitude == pytest.approx(59.33)
    assert jump.weather is not None
    assert jump.weather.summary == "Mainly clear"


def test_create_jump_without_weather_has_no_coordinates(jump_service):
    jump = jump_service.create_jump(1, new_jump(1))
    assert jump.weather is None
    assert not jump.has_coordinates


def test_duplicate_jump_number_is_rejected_per_user(jump_service):
    jump_service.create_jump(1, new_jump(5))
    with pytest.raises(ConflictError):
        jump_service.create_jump(1, new_jump(5))
    jump_service.create_jump(2, new_jump(5))  # another user may use the same number


@pytest.mark.parametrize("overrides", [{"jump_number": 0}, {"location": "  "}])
def test_invalid_jump_is_rejected(jump_service, overrides):
    with pytest.raises(ValidationError):
        jump_service.create_jump(1, new_jump(**{"number": 1, **overrides}))


def test_list_sort_and_search(jump_service):
    for number in (2, 9, 4):
        jump_service.create_jump(1, new_jump(number))
    assert [j.jump_number for j in jump_service.list_jumps(1)] == [9, 4, 2]
    assert [j.jump_number for j in jump_service.list_jumps(1, descending=False)] == [2, 4, 9]
    assert [j.jump_number for j in jump_service.list_jumps(1, jump_number=4)] == [4]
    assert jump_service.latest_jump(1).jump_number == 9


def test_rate_jump(jump_service):
    jump = jump_service.create_jump(1, new_jump(1))
    assert jump_service.rate_jump(1, jump.id, JumpRating.HAPPY).rating is JumpRating.HAPPY
    assert jump_service.rate_jump(1, jump.id, None).rating is None


def test_other_users_jumps_are_not_visible(jump_service):
    jump = jump_service.create_jump(1, new_jump(1))
    with pytest.raises(NotFoundError):
        jump_service.get_jump(2, jump.id)
