"""Import every model so SQLAlchemy metadata (and Alembic autogenerate) sees all tables."""

from app.core.database import Base
from app.services.auth.models import User
from app.services.orders.models import Order, OrderItem
from app.services.products.models import Product

__all__ = ["Base", "Order", "OrderItem", "Product", "User"]
