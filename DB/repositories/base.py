"""Repository abstractions. Services depend on these, never on a concrete database class."""

from abc import ABC, abstractmethod

from DB.models import Jump, User


class UserRepository(ABC):
    @abstractmethod
    def get_by_id(self, user_id: int) -> User | None: ...

    @abstractmethod
    def get_by_username(self, username: str) -> User | None: ...

    @abstractmethod
    def add(self, user: User) -> User: ...

    @abstractmethod
    def save(self, user: User) -> User: ...


class JumpRepository(ABC):
    @abstractmethod
    def list_for_user(
        self, user_id: int, *, descending: bool = True, jump_number: int | None = None
    ) -> list[Jump]: ...

    @abstractmethod
    def get_for_user(self, user_id: int, jump_id: int) -> Jump | None: ...

    @abstractmethod
    def latest_for_user(self, user_id: int) -> Jump | None: ...

    @abstractmethod
    def max_jump_number(self, user_id: int) -> int | None: ...

    @abstractmethod
    def number_exists(self, user_id: int, jump_number: int) -> bool: ...

    @abstractmethod
    def add(self, jump: Jump) -> Jump: ...

    @abstractmethod
    def save(self, jump: Jump) -> Jump: ...
