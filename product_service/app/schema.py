from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime
from typing import List


class ProductCreate(BaseModel):
    category_id: int
    name: str
    description: str | None = None
    price: float
    stock: int
    status: bool = True
    image: str | None = None




class ProductResponse(BaseModel):
    id: int
    category_id: int
    name: str
    description: str | None
    price: float
    stock: int
    status: bool
    image: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)





class CartItemCreate(BaseModel):
    product_id: int
    quantity: int = 1


class CartItemUpdate(BaseModel):
    quantity: int


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    quantity: int

    model_config = ConfigDict(from_attributes=True)


class CartResponse(BaseModel):
    id: int
    user_id: str
    items: List[CartItemResponse]

    model_config = ConfigDict(from_attributes=True)