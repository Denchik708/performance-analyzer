from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.analytics import (
    SummaryResponse,
    TopProductResponse,
    TopUserResponse,
    SalesByCategoryResponse,
    DailySalesResponse
)
from app.services.analytics import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])

def get_analytics_service(session: AsyncSession = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(session)

@router.get("/summary", response_model=SummaryResponse)
async def get_summary(service: AnalyticsService = Depends(get_analytics_service)):
    return await service.get_summary()

@router.get("/top-products", response_model=list[TopProductResponse])
async def get_top_products(service: AnalyticsService = Depends(get_analytics_service),
                           limit: int = Query(default=10, ge=1, le=100)):
    return await service.get_top_products(limit)

@router.get("/top-users", response_model=list[TopUserResponse])
async def get_top_users(service: AnalyticsService = Depends(get_analytics_service),
                           limit: int = Query(default=10, ge=1, le=100)):
    return await service.get_top_users(limit)

@router.get("/sales-by-category", response_model=list[SalesByCategoryResponse])
async def get_sales_by_category(service: AnalyticsService = Depends(get_analytics_service)):
    return await service.get_sales_by_category()

@router.get("/daily-sales", response_model=list[DailySalesResponse])
async def get_daily_sales(service: AnalyticsService = Depends(get_analytics_service)):
    return await service.get_daily_sales()

