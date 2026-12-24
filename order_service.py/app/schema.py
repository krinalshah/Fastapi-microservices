
from pydantic import BaseModel, ConfigDict, Field
from typing import List, Optional
from decimal import Decimal
from datetime import datetime
from uuid import UUID


# Product information inside order item
class OrderProductResponse(BaseModel):
    id: int
    name: str
    price: Decimal

    model_config = ConfigDict(from_attributes=True)


# Create order item
class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(gt=0)


# Order item response
class OrderItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int
    price: Decimal
    product: Optional[OrderProductResponse] = None

    model_config = ConfigDict(from_attributes=True)


# Create order
class OrderCreate(BaseModel):
    shipping_address: str
    items: List[OrderItemCreate] = Field(min_length=1)


# Update order status
class OrderStatusUpdate(BaseModel):
    order_status: str


# Order response
class OrderResponse(BaseModel):
    id: int
    user_id: UUID
    total_amount: Decimal
    shipping_address: str
    order_status: str
    created_at: datetime
    items: List[OrderItemResponse] = []

    model_config = ConfigDict(from_attributes=True)
