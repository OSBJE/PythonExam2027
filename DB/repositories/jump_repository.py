from sqlalchemy import func, select
from sqlalchemy.orm import Session

from DB.models import Jump
from DB.repositories.base import JumpRepository


class SqlJumpRepository(JumpRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_for_user(
        self, user_id: int, *, descending: bool = True, jump_number: int | None = None
    ) -> list[Jump]:
        order = Jump.jump_number.desc() if descending else Jump.jump_number.asc()
        query = select(Jump).where(Jump.user_id == user_id)
        if jump_number is not None:
            query = query.where(Jump.jump_number == jump_number)
        return list(self._session.scalars(query.order_by(order)).unique())

    def get_for_user(self, user_id: int, jump_id: int) -> Jump | None:
        return self._session.scalar(
            select(Jump).where(Jump.id == jump_id, Jump.user_id == user_id)
        )

    def latest_for_user(self, user_id: int) -> Jump | None:
        return self._session.scalars(
            select(Jump)
            .where(Jump.user_id == user_id)
            .order_by(Jump.jump_number.desc())
            .limit(1)
        ).first()

    def max_jump_number(self, user_id: int) -> int | None:
        return self._session.scalar(
            select(func.max(Jump.jump_number)).where(Jump.user_id == user_id)
        )

    def number_exists(self, user_id: int, jump_number: int) -> bool:
        count = self._session.scalar(
            select(func.count(Jump.id)).where(
                Jump.user_id == user_id, Jump.jump_number == jump_number
            )
        )
        return bool(count)

    def add(self, jump: Jump) -> Jump:
        self._session.add(jump)
        self._session.commit()
        return jump

    def save(self, jump: Jump) -> Jump:
        self._session.commit()
        return jump
