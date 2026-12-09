from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class SummaryResponse(BaseModel):
    total_orders: int
    total_revenue: Decimal
    average_order_value: Decimal


class TopProductResponse(BaseModel):
    product_id: int
    product_name: str
    total_quantity: int
    total_revenue: Decimal


class TopUserResponse(BaseModel):
    user_id: int
    user_name: str
    total_orders: int
    total_spent: Decimal


class SalesByCategoryResponse(BaseModel):
    category: str
    total_orders: int
    total_quantity: int
    total_revenue: Decimal


class DailySalesResponse(BaseModel):
    date: date
    total_orders: int
    total_revenue: Decimal
