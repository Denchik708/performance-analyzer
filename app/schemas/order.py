from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.order import CheckStatus


class OrderBase(BaseModel):
    user_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    quantity: int = Field(gt=0)


class OrderCreate(OrderBase):
    pass


class OrderResponse(OrderBase):
    id: int
    total_price: Decimal
    status: CheckStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
