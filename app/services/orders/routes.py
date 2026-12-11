import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.deps import CurrentAdmin, CurrentUser, DbSession
from app.services.orders import service
from app.services.orders.models import OrderStatus
from app.services.orders.schemas import OrderCreate, OrderListResponse, OrderResponse, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(data: OrderCreate, db: DbSession, user: CurrentUser) -> OrderResponse:
    """Place an order. Stock is reserved atomically; duplicated products are merged."""
    return OrderResponse.model_validate(await service.create_order(db, user, data))


@router.get("", response_model=OrderListResponse)
async def list_orders(
    db: DbSession,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 10,
    status_filter: Annotated[OrderStatus | None, Query(alias="status")] = None,
) -> OrderListResponse:
    """List the authenticated user's orders (admins see every order)."""
    return await service.list_orders(db, user, page=page, page_size=page_size, status=status_filter)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(order_id: uuid.UUID, db: DbSession, user: CurrentUser) -> OrderResponse:
    """Get one order. Customers can only see their own orders."""
    return OrderResponse.model_validate(await service.get_order_for_user(db, order_id, user))


@router.post("/{order_id}/cancel", response_model=OrderResponse)
async def cancel_order(order_id: uuid.UUID, db: DbSession, user: CurrentUser) -> OrderResponse:
    """Cancel one of your own orders while it is still pending. Stock is returned."""
    return OrderResponse.model_validate(await service.cancel_as_customer(db, order_id, user))


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: uuid.UUID, data: OrderStatusUpdate, db: DbSession, _: CurrentAdmin
) -> OrderResponse:
    """Move an order through its lifecycle (admin only).

    Allowed flow: `pending → confirmed → shipped → delivered`, and
    `pending/confirmed → cancelled` (stock is returned on cancellation).
    """
    return OrderResponse.model_validate(await service.update_status_as_admin(db, order_id, data.status))
