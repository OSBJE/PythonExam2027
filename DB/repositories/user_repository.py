from sqlalchemy import select
from sqlalchemy.orm import Session

from DB.models import User
from DB.repositories.base import UserRepository


class SqlUserRepository(UserRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, user_id: int) -> User | None:
        return self._session.get(User, user_id)

    def get_by_username(self, username: str) -> User | None:
        return self._session.scalar(select(User).where(User.username == username))

    def add(self, user: User) -> User:
        self._session.add(user)
        self._session.commit()
        return user

    def save(self, user: User) -> User:
        self._session.commit()
        return user
