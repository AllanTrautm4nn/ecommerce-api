import math
import uuid
from typing import Literal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.services.products.models import Product
from app.services.products.schemas import ProductCreate, ProductListResponse, ProductResponse, ProductUpdate

SortField = Literal["name", "-name", "price", "-price", "created_at", "-created_at"]


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def list_products(
    db: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None,
    sort: SortField,
    include_inactive: bool = False,
) -> ProductListResponse:
    query = select(Product)
    if not include_inactive:
        query = query.where(Product.is_active.is_(True))
    if search:
        query = query.where(Product.name.ilike(f"%{_escape_like(search)}%", escape="\\"))

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()

    column = getattr(Product, sort.lstrip("-"))
    order = column.desc() if sort.startswith("-") else column.asc()
    query = query.order_by(order, Product.id).offset((page - 1) * page_size).limit(page_size)
    products = (await db.execute(query)).scalars().all()

    return ProductListResponse(
        items=[ProductResponse.model_validate(p) for p in products],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


async def get_product(db: AsyncSession, product_id: uuid.UUID, *, include_inactive: bool = False) -> Product:
    product = await db.get(Product, product_id)
    if product is None or (not product.is_active and not include_inactive):
        raise NotFoundError("Product not found")
    return product


async def create_product(db: AsyncSession, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def update_product(db: AsyncSession, product_id: uuid.UUID, data: ProductUpdate) -> Product:
    product = await get_product(db, product_id, include_inactive=True)
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is None and field != "description":
            continue  # name/price/is_active cannot be cleared
        setattr(product, field, value)
    await db.flush()
    await db.refresh(product)
    return product


async def adjust_stock(db: AsyncSession, product_id: uuid.UUID, delta: int) -> Product:
    """Atomically add/remove stock. The WHERE clause prevents going below zero under concurrency."""
    await get_product(db, product_id, include_inactive=True)
    result = await db.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock + delta >= 0)
        .values(stock=Product.stock + delta)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount == 0:
        raise BusinessRuleError("Insufficient stock")
    product = await get_product(db, product_id, include_inactive=True)
    await db.refresh(product)
    return product
