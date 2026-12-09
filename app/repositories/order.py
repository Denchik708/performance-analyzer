from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Order
from app.models.order import CheckStatus


class OrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, user_id: int, product_id: int, quantity: int, total_price: Decimal
    ) -> Order:
        order = Order(
            user_id=user_id,
            product_id=product_id,
            quantity=quantity,
            total_price=total_price,
        )
        self.session.add(order)
        await self.session.flush()
        await self.session.refresh(order)
        return order

    async def get_by_id(self, order_id: int) -> Order | None:
        return await self.session.get(Order, order_id)

    async def get_all(
        self,
        limit: int = 100,
        offset: int = 0,
        user_id: int | None = None,
        status: CheckStatus | None = None,
    ) -> list[Order]:
        query = select(Order).order_by(Order.id).offset(offset).limit(limit)
        if user_id is not None:
            query = query.where(Order.user_id == user_id)
        if status is not None:
            query = query.where(Order.status == status.value)
        result = await self.session.execute(query)
        return list(result.scalars().all())
