from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Product


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, name: str, description: str | None, price: Decimal, category: str
    ) -> Product:
        product = Product(
            name=name, description=description, price=price, category=category
        )
        self.session.add(product)
        await self.session.flush()
        await self.session.refresh(product)
        return product

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self.session.get(Product, product_id)

    async def get_all(
        self, limit: int = 100, offset: int = 0, category: str | None = None
    ) -> list[Product]:
        result = select(Product).order_by(Product.id).offset(offset).limit(limit)
        if category is not None:
            result = result.where(Product.category == category)
        products = await self.session.execute(result)
        return list(products.scalars().all())
