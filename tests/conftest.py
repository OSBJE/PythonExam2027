import pytest

from API import create_app
from API.container import ServiceContainer
from Logic.security import PasswordHasher
from Logic.services import JumpService, ShareService, UserService, WeatherService
from tests.fakes import (
    FakeGeocoder,
    FakeJumpRepository,
    FakeUserRepository,
    FakeWeatherProvider,
)


@pytest.fixture
def fast_hasher() -> PasswordHasher:
    # Low scrypt cost: tests stay fast, the algorithm is the same.
    return PasswordHasher(n=2**4)


@pytest.fixture
def user_service(fast_hasher) -> UserService:
    return UserService(FakeUserRepository(), fast_hasher)


@pytest.fixture
def jump_service() -> JumpService:
    return JumpService(FakeJumpRepository())


@pytest.fixture
def container(fast_hasher) -> ServiceContainer:
    return ServiceContainer(
        users=UserService(FakeUserRepository(), fast_hasher),
        jumps=JumpService(FakeJumpRepository()),
        weather=WeatherService(FakeGeocoder(), FakeWeatherProvider()),
        share=ShareService(),
    )


@pytest.fixture
def client(container):
    app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"}, container=container)
    return app.test_client()


@pytest.fixture
def auth_header(client) -> dict[str, str]:
    client.post("/auth/register", json={"username": "ola", "password": "pw", "email": "o@x.se"})
    token = client.post("/auth/login", json={"username": "ola", "password": "pw"}).json["token"]
    return {"Authorization": f"Bearer {token}"}
