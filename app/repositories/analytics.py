from sqlalchemy.ext.asyncio import AsyncSession
from decimal import Decimal
from collections.abc import Sequence
from sqlalchemy import select, func, desc, RowMapping
from app.models import Product, Order, User
from app.models.order import CheckStatus
from analyzer.timing import measure_time



class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @measure_time
    async def get_summary(self) -> dict[str, int | Decimal]:
        query = (
            select(
                func.count(Order.id).label("total_orders"),
                func.coalesce(func.sum(Order.total_price), 0).label("total_revenue"),
                func.coalesce(func.avg(Order.total_price), 0).label("average_order_value")
            )
            .where(Order.status == CheckStatus.COMPLETED.value)
        )
        result = await self.session.execute(query)
        return dict(result.mappings().one())

    @measure_time
    async def get_top_products(self, limit: int = 10) -> Sequence[RowMapping]:
        query = (select(Product.id.label("product_id"),
        Product.name.label('product_name'),
        func.coalesce(func.sum(Order.quantity), 0).label("total_quantity"),
        func.coalesce(func.sum(Order.total_price), 0).label("total_revenue"))
        .select_from(Product)
        .join(Order, Product.id == Order.product_id)
        .where(Order.status == CheckStatus.COMPLETED.value)
        .group_by(Product.id, Product.name)
        .order_by(desc("total_quantity"))
        .limit(limit))
        result = await self.session.execute(query)
        return result.mappings().all()

    @measure_time
    async def get_top_users(self, limit: int = 10) -> Sequence[RowMapping]:
        query = (select(User.id.label("user_id"),
        User.name.label('user_name'),
        func.count(Order.id).label("total_orders"),
        func.coalesce(func.sum(Order.total_price), 0).label("total_spent"))
        .select_from(User)
        .join(Order, User.id == Order.user_id)
        .where(Order.status == CheckStatus.COMPLETED.value)
        .group_by(User.id, User.name)
        .order_by(desc("total_spent"))
        .limit(limit))
        result = await self.session.execute(query)
        return result.mappings().all()

    @measure_time
    async def get_sales_by_category(self) -> Sequence[RowMapping]:
        query = (select(Product.category.label("category"),
        func.count(Order.id).label("total_orders"),
        func.coalesce(func.sum(Order.quantity), 0).label("total_quantity"),
        func.coalesce(func.sum(Order.total_price), 0).label("total_revenue"))
        .select_from(Product)
        .join(Order, Product.id == Order.product_id)
        .where(Order.status == CheckStatus.COMPLETED.value)
        .group_by(Product.category)
        .order_by(desc("total_revenue")))
        result = await self.session.execute(query)
        return result.mappings().all()

    @measure_time
    async def get_daily_sales(self) -> Sequence[RowMapping]:
        query = (
            select(
                func.date(Order.created_at).label("date"),
                func.count(Order.id).label("total_orders"),
                func.coalesce(func.sum(Order.total_price), 0).label("total_revenue")
            )
            .select_from(Order)
            .where(Order.status == CheckStatus.COMPLETED.value)
            .group_by(func.date(Order.created_at))
            .order_by("date")
        )
        result = await self.session.execute(query)
        return result.mappings().all()


