from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.analytics import AnalyticsRepository
from app.schemas.analytics import (
    DailySalesResponse,
    SalesByCategoryResponse,
    SummaryResponse,
    TopProductResponse,
    TopUserResponse,
)


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = AnalyticsRepository(session)

    async def get_summary(self) -> SummaryResponse:
        summary = await self.repository.get_summary()
        result = SummaryResponse.model_validate(summary)
        return result

    async def get_top_products(self, limit: int = 10) -> list[TopProductResponse]:
        top_products = await self.repository.get_top_products(limit)
        result = [TopProductResponse.model_validate(row) for row in top_products]
        return result

    async def get_top_users(self, limit: int = 10) -> list[TopUserResponse]:
        top_users = await self.repository.get_top_users(limit)
        result = [TopUserResponse.model_validate(row) for row in top_users]
        return result

    async def get_sales_by_category(self) -> list[SalesByCategoryResponse]:
        sales_by_category = await self.repository.get_sales_by_category()
        result = [
            SalesByCategoryResponse.model_validate(row) for row in sales_by_category
        ]
        return result

    async def get_daily_sales(self) -> list[DailySalesResponse]:
        daily_sales = await self.repository.get_daily_sales()
        result = [DailySalesResponse.model_validate(row) for row in daily_sales]
        return result
