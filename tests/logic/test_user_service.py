import pytest

from Logic.errors import AuthenticationError, ConflictError


def test_register_hashes_the_password(user_service):
    user = user_service.register("ola", "secret", "ola@example.com")
    assert user.id == 1
    assert user.password_hash != b"secret"
    assert len(user.password_salt) == 16


def test_register_accepts_empty_fields_because_the_demo_has_no_checks(user_service):
    user = user_service.register("x", "", "")
    assert user.email is None


def test_register_rejects_a_taken_username(user_service):
    user_service.register("ola", "a", None)
    with pytest.raises(ConflictError):
        user_service.register("ola", "b", None)


def test_authenticate(user_service):
    user_service.register("ola", "secret", None)
    assert user_service.authenticate("ola", "secret").username == "ola"
    with pytest.raises(AuthenticationError):
        user_service.authenticate("ola", "wrong")
    with pytest.raises(AuthenticationError):
        user_service.authenticate("nobody", "secret")


def test_update_profile_changes_password_and_mail(user_service):
    user = user_service.register("ola", "old", "old@x.se")
    user_service.update_profile(user.id, password="new", email="new@x.se")
    assert user_service.authenticate("ola", "new").email == "new@x.se"


def test_update_profile_keeps_password_when_empty(user_service):
    user = user_service.register("ola", "old", None)
    user_service.update_profile(user.id, username="ola2", password="")
    assert user_service.authenticate("ola2", "old").id == user.id


def test_update_profile_rejects_a_taken_username(user_service):
    user_service.register("ola", "a", None)
    kari = user_service.register("kari", "b", None)
    with pytest.raises(ConflictError):
        user_service.update_profile(kari.id, username="ola")
