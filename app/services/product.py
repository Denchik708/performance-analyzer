from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ProductNotFoundError
from app.models import Product
from app.repositories.product import ProductRepository
from app.schemas.product import ProductCreate


class ProductService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = ProductRepository(self.session)

    async def create_product(self, data: ProductCreate) -> Product:
        try:
            product = await self.repository.create(
                name=data.name,
                description=data.description,
                price=data.price,
                category=data.category,
            )
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise
        return product

    async def get_product_by_id(self, product_id: int) -> Product:
        product = await self.repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError()
        return product

    async def get_products(
        self, limit: int = 100, offset: int = 0, category: str | None = None
    ) -> list[Product]:
        return await self.repository.get_all(
            limit=limit, offset=offset, category=category
        )
