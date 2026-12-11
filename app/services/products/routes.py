import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentAdmin, DbSession
from app.services.products import service
from app.services.products.schemas import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
    StockUpdate,
)
from app.services.products.service import SortField

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductListResponse)
async def list_products(
    db: DbSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    search: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    sort: Annotated[SortField, Query(description="Prefix with '-' for descending order")] = "name",
) -> ProductListResponse:
    """List active products (public, paginated, with search by name)."""
    return await service.list_products(db, page=page, page_size=page_size, search=search, sort=sort)


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(product_id: uuid.UUID, db: DbSession) -> ProductResponse:
    """Get a single active product."""
    return ProductResponse.model_validate(await service.get_product(db, product_id))


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(data: ProductCreate, db: DbSession, _: CurrentAdmin) -> ProductResponse:
    """Create a product (admin only)."""
    return ProductResponse.model_validate(await service.create_product(db, data))


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(product_id: uuid.UUID, data: ProductUpdate, db: DbSession, _: CurrentAdmin) -> ProductResponse:
    """Partially update a product (admin only). Set `is_active=false` to hide it from the catalog."""
    return ProductResponse.model_validate(await service.update_product(db, product_id, data))


@router.patch("/{product_id}/stock", response_model=ProductResponse)
async def update_stock(product_id: uuid.UUID, data: StockUpdate, db: DbSession, _: CurrentAdmin) -> ProductResponse:
    """Add (positive) or remove (negative) units from stock (admin only)."""
    return ProductResponse.model_validate(await service.adjust_stock(db, product_id, data.quantity))
