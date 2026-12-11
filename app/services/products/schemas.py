import uuid
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ProductName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]
Price = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class ProductCreate(BaseModel):
    name: ProductName
    description: Description | None = None
    price: Price
    stock: int = Field(default=0, ge=0)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"name": "Camiseta básica", "description": "100% algodão", "price": "59.90", "stock": 25}
        }
    )


class ProductUpdate(BaseModel):
    name: ProductName | None = None
    description: Description | None = None
    price: Price | None = None
    is_active: bool | None = None


class StockUpdate(BaseModel):
    quantity: int = Field(description="Positive to add stock, negative to remove", examples=[10, -3])


class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    price: Decimal
    stock: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    pages: int
