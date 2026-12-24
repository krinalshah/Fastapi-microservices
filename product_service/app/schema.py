from pydantic import BaseModel, ConfigDict
from uuid import UUID
from datetime import datetime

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