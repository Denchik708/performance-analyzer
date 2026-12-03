from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ProductNotFoundError
from app.schemas.product import ProductResponse, ProductCreate
from app.services.product import ProductService

router = APIRouter(prefix="/products", tags=["Products"])

async def get_product_service(session: AsyncSession = Depends(get_db)) -> ProductService:
    return ProductService(session)

@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(data: ProductCreate, service: ProductService = Depends(get_product_service)):
    product = await service.create_product(data)
    return product

@router.get("/{product_id}", response_model=ProductResponse, status_code=200)
async def get_product_by_id(product_id: int, service: ProductService = Depends(get_product_service)):
    try:
        product = await service.get_product_by_id(product_id)
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@router.get("/", response_model=list[ProductResponse], status_code=200)
async def get_products(limit: int = Query(default=100, ge=1, le=1000),
                    offset: int =  Query(default=0, ge=0),
                    category: str | None = Query(default=None, min_length=1, max_length=100),
                    service: ProductService = Depends(get_product_service)):
    return await service.get_products(limit, offset, category)

