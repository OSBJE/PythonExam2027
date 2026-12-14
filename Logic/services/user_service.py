from DB.models import User
from DB.repositories import UserRepository
from Logic.errors import AuthenticationError, ConflictError, NotFoundError
from Logic.security import PasswordHasher


class UserService:
    """Registration, login and profile changes.

    The spec asks for no input checks on sign-up (demo), so the only rule enforced here is
    that usernames are unique.
    """

    def __init__(self, users: UserRepository, hasher: PasswordHasher) -> None:
        self._users = users
        self._hasher = hasher

    def register(self, username: str, password: str, email: str | None) -> User:
        if self._users.get_by_username(username) is not None:
            raise ConflictError(f"The username '{username}' is already taken.")
        password_hash, salt = self._hasher.hash(password)
        user = User(
            username=username,
            password_hash=password_hash,
            password_salt=salt,
            email=email or None,
        )
        return self._users.add(user)

    def authenticate(self, username: str, password: str) -> User:
        user = self._users.get_by_username(username)
        if user is None or not self._hasher.verify(
            password, user.password_hash, user.password_salt
        ):
            raise AuthenticationError("Wrong username or password.")
        return user

    def get(self, user_id: int) -> User:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

    def update_profile(
        self,
        user_id: int,
        *,
        username: str | None = None,
        password: str | None = None,
        email: str | None = None,
    ) -> User:
        user = self.get(user_id)
        if username is not None and username != user.username:
            if self._users.get_by_username(username) is not None:
                raise ConflictError(f"The username '{username}' is already taken.")
            user.username = username
        if password:
            user.password_hash, user.password_salt = self._hasher.hash(password)
        if email is not None:
            user.email = email or None
        return self._users.save(user)
