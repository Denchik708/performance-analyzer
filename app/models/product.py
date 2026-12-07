from decimal import Decimal
from sqlalchemy import String, Text, Numeric, DateTime, func, CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.core.database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.order import Order


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),server_default=func.now(),
    nullable=False)

    __table_args__ = (CheckConstraint('price > 0', name="ck_products_price_positive"),
                      Index(
                          "ix_products_category",
                          "category"
                      ),
                      )

    orders: Mapped[list["Order"]] = relationship(back_populates="product")