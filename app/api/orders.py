from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import (
    UserNotFoundError,
    ProductNotFoundError,
    OrderNotFoundError
)
from app.models.order import CheckStatus
from app.schemas.order import OrderResponse, OrderCreate
from app.services.order import OrderService

router = APIRouter(prefix="/orders", tags=["Orders"])

def get_order_service(session: AsyncSession = Depends(get_db)) -> OrderService:
    return OrderService(session)

@router.post('/', response_model=OrderResponse, status_code=201)
async def create_order(data: OrderCreate, service: OrderService = Depends(get_order_service)):
    try:
        order = await service.create_order(data)
    except UserNotFoundError:
        raise HTTPException(status_code=404, detail="User not found")
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found")
    return order

@router.get('/{order_id}', response_model=OrderResponse, status_code=200)
async def get_order_by_id(order_id: int, service: OrderService = Depends(get_order_service)):
    try:
        order = await service.get_order_by_id(order_id)
    except OrderNotFoundError:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@router.get("/", response_model=list[OrderResponse], status_code=200)
async def get_orders(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    user_id: int | None = Query(default=None, gt=0),
    status: CheckStatus | None = Query(default=None),
    service: OrderService = Depends(get_order_service)
):
    return await service.get_orders(
        limit=limit,
        offset=offset,
        user_id=user_id,
        status=status
    )

