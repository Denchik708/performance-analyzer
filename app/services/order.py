from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    OrderNotFoundError,
    ProductNotFoundError,
    UserNotFoundError,
)
from app.models import Order
from app.models.order import CheckStatus
from app.repositories.order import OrderRepository
from app.repositories.product import ProductRepository
from app.repositories.user import UserRepository
from app.schemas.order import OrderCreate


class OrderService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.order_repository = OrderRepository(self.session)
        self.user_repository = UserRepository(self.session)
        self.product_repository = ProductRepository(self.session)

    async def create_order(self, data: OrderCreate) -> Order:
        user = await self.user_repository.get_by_id(data.user_id)
        if user is None:
            raise UserNotFoundError
        product = await self.product_repository.get_by_id(data.product_id)
        if product is None:
            raise ProductNotFoundError
        total_price = product.price * data.quantity
        try:
            order = await self.order_repository.create(
                user_id=user.id,
                product_id=product.id,
                quantity=data.quantity,
                total_price=total_price,
            )
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise
        return order

    async def get_order_by_id(self, order_id: int) -> Order:
        order = await self.order_repository.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError
        return order

    async def get_orders(
        self,
        limit: int = 100,
        offset: int = 0,
        user_id: int | None = None,
        status: CheckStatus | None = None,
    ) -> list[Order]:
        return await self.order_repository.get_all(
            limit=limit, offset=offset, user_id=user_id, status=status
        )
