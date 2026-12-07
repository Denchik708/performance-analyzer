from datetime import datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    ForeignKey,
    CheckConstraint,
    Numeric,
    String,
    DateTime,
    func,
    Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.product import Product


class CheckStatus(Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete="RESTRICT"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id', ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[int] = mapped_column(nullable=False)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12,2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=CheckStatus.PENDING.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
    nullable=False)

    __table_args__ = (CheckConstraint('quantity > 0', name='order_quantity'),
                      CheckConstraint('total_price > 0', name='order_total_price'),
                      Index(
                          "ix_orders_user_id",
                          "user_id"
                      ),
                      Index(
                          "ix_orders_product_id",
                          "product_id"
                      ),
                      Index(
                          "ix_orders_status_created_at",
                          "status",
                          "created_at"
                      ),
                      Index(
                          "ix_orders_status_user_id",
                          "status",
                          "user_id"
                      ),
                      )

    user: Mapped['User'] = relationship(back_populates="orders")
    product: Mapped['Product'] = relationship(back_populates="orders")