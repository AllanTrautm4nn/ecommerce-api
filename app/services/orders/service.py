import math
import uuid
from collections import Counter
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.services.auth.models import User
from app.services.orders.models import ALLOWED_TRANSITIONS, Order, OrderItem, OrderStatus
from app.services.orders.schemas import OrderCreate, OrderListResponse, OrderResponse
from app.services.products.models import Product

# Statuses in which the reserved stock is returned when the order is cancelled.
_RESTOCK_ON_CANCEL = {OrderStatus.pending, OrderStatus.confirmed}
# Statuses in which the customer can cancel their own order.
_CUSTOMER_CANCELLABLE = {OrderStatus.pending}


async def _load_order(db: AsyncSession, order_id: uuid.UUID, *, lock: bool = False) -> Order:
    query = select(Order).where(Order.id == order_id)
    if lock:
        query = query.with_for_update()
    order = (await db.execute(query)).scalar_one_or_none()
    if order is None:
        raise NotFoundError("Order not found")
    return order


async def _reload(db: AsyncSession, order: Order) -> Order:
    await db.flush()
    await db.refresh(order, attribute_names=["items", "status", "updated_at"])
    return order


async def create_order(db: AsyncSession, user: User, data: OrderCreate) -> Order:
    """Create an order and reserve stock in a single transaction.

    Products are locked (SELECT ... FOR UPDATE) in a fixed order to avoid both
    overselling and deadlocks when concurrent orders touch the same products.
    """
    quantities: Counter[uuid.UUID] = Counter()
    for item in data.items:  # merge duplicated product lines
        quantities[item.product_id] += item.quantity

    product_ids = sorted(quantities)
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)).order_by(Product.id).with_for_update())
    products = {p.id: p for p in result.scalars().all()}

    missing = [str(pid) for pid in product_ids if pid not in products or not products[pid].is_active]
    if missing:
        raise NotFoundError(f"Product(s) not found: {', '.join(missing)}")

    total = Decimal("0.00")
    order_items: list[OrderItem] = []
    for item in data.items:
        product = products[item.product_id]
        if item.product_id not in quantities:
            continue  # already processed as part of a merged line
        quantity = quantities.pop(item.product_id)
        if product.stock < quantity:
            raise BusinessRuleError(f"Insufficient stock for '{product.name}' (available: {product.stock})")

        product.stock -= quantity
        total += product.price * quantity
        order_items.append(
            OrderItem(
                product_id=product.id,
                product_name=product.name,
                quantity=quantity,
                unit_price=product.price,
            )
        )

    order = Order(user_id=user.id, total=total.quantize(Decimal("0.01")), items=order_items)
    db.add(order)
    return await _reload(db, order)


async def list_orders(
    db: AsyncSession,
    user: User,
    *,
    page: int,
    page_size: int,
    status: OrderStatus | None,
) -> OrderListResponse:
    query = select(Order)
    if not user.is_admin:
        query = query.where(Order.user_id == user.id)
    if status is not None:
        query = query.where(Order.status == status)

    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar_one()
    query = query.order_by(Order.created_at.desc(), Order.id).offset((page - 1) * page_size).limit(page_size)
    orders = (await db.execute(query)).scalars().all()

    return OrderListResponse(
        items=[OrderResponse.model_validate(o) for o in orders],
        total=total,
        page=page,
        page_size=page_size,
        pages=math.ceil(total / page_size) if total else 0,
    )


async def get_order_for_user(db: AsyncSession, order_id: uuid.UUID, user: User) -> Order:
    order = await _load_order(db, order_id)
    # Return 404 (not 403) so other users' order ids are not disclosed.
    if order.user_id != user.id and not user.is_admin:
        raise NotFoundError("Order not found")
    return order


async def _restock(db: AsyncSession, order: Order) -> None:
    product_ids = sorted({item.product_id for item in order.items})
    result = await db.execute(select(Product).where(Product.id.in_(product_ids)).order_by(Product.id).with_for_update())
    products = {p.id: p for p in result.scalars().all()}
    for item in order.items:
        product = products.get(item.product_id)
        if product is not None:
            product.stock += item.quantity


async def change_status(db: AsyncSession, order: Order, new_status: OrderStatus) -> Order:
    if new_status == order.status:
        return order
    if new_status not in ALLOWED_TRANSITIONS[order.status]:
        raise BusinessRuleError(f"Cannot change order status from '{order.status}' to '{new_status}'")

    if new_status == OrderStatus.cancelled and order.status in _RESTOCK_ON_CANCEL:
        await _restock(db, order)
    order.status = new_status
    return await _reload(db, order)


async def update_status_as_admin(db: AsyncSession, order_id: uuid.UUID, new_status: OrderStatus) -> Order:
    order = await _load_order(db, order_id, lock=True)
    return await change_status(db, order, new_status)


async def cancel_as_customer(db: AsyncSession, order_id: uuid.UUID, user: User) -> Order:
    order = await _load_order(db, order_id, lock=True)
    if order.user_id != user.id:
        raise NotFoundError("Order not found")
    if order.status not in _CUSTOMER_CANCELLABLE:
        raise BusinessRuleError("Only pending orders can be cancelled by the customer")
    return await change_status(db, order, OrderStatus.cancelled)
