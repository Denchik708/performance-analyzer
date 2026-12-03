from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User
from app.core.exceptions import UserAlreadyExistsError, UserNotFoundError
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate
from sqlalchemy.exc import IntegrityError


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(self.session)

    async def create_user(self, data: UserCreate) -> User:
        user_email = data.email
        result = await self.repository.get_by_email(user_email)
        if result is not None:
            raise UserAlreadyExistsError()
        try:
            user = await self.repository.create(name=data.name, email=data.email)
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            result = await self.repository.get_by_email(user_email)
            if result is not None:
                raise UserAlreadyExistsError()
            raise
        return user

    async def get_user_by_id(self, user_id: int) -> User:
        user = await self.repository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return user

    async def get_users(self, limit: int = 100, offset: int = 0) -> list[User]:
        users = await self.repository.get_all(limit, offset)
        return users





