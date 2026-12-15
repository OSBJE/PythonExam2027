from DB.repositories.base import JumpRepository, UserRepository
from DB.repositories.jump_repository import SqlJumpRepository
from DB.repositories.user_repository import SqlUserRepository

__all__ = ["JumpRepository", "SqlJumpRepository", "SqlUserRepository", "UserRepository"]


#laver vores repositories som er metoder der kalder databasen