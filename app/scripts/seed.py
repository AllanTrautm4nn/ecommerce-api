"""Load demo data: one admin, one customer and a sample product catalog.

Usage:
    python -m app.scripts.seed

Safe to run many times: existing users and products are reused, demo accounts get
their demo password and role back, and sample products are reactivated with their
stock topped up. Credentials come from the DEMO_* settings (see .env.example).
"""

import asyncio
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import AsyncSessionLocal, engine
from app.core.security import hash_password
from app.services.auth.models import User
from app.services.products.models import Product

SAMPLE_PRODUCTS: list[dict] = [
    {
        "name": "Camiseta Básica Preta",
        "description": "Camiseta 100% algodão, malha fio 30.",
        "price": "59.90",
        "stock": 50,
    },
    {"name": "Calça Jeans Slim", "description": "Jeans com elastano, lavagem escura.", "price": "189.90", "stock": 30},
    {
        "name": "Tênis Casual Branco",
        "description": "Tênis em couro sintético, solado de borracha.",
        "price": "249.00",
        "stock": 20,
    },
    {
        "name": 'Mochila Notebook 15"',
        "description": "Mochila impermeável com compartimento acolchoado.",
        "price": "159.90",
        "stock": 15,
    },
    {
        "name": "Garrafa Térmica 500ml",
        "description": "Aço inox, mantém a temperatura por 12 horas.",
        "price": "79.90",
        "stock": 40,
    },
    {
        "name": "Fone Bluetooth",
        "description": "Fone sem fio com estojo de carregamento.",
        "price": "199.90",
        "stock": 25,
    },
    {
        "name": "Caneca de Cerâmica",
        "description": "Caneca 350ml, pode ir ao micro-ondas.",
        "price": "34.90",
        "stock": 60,
    },
    {"name": "Boné Aba Curva", "description": "Boné ajustável, bordado frontal.", "price": "69.90", "stock": 35},
    {
        "name": "Relógio Digital",
        "description": "Resistente à água, cronômetro e alarme.",
        "price": "129.90",
        "stock": 3,
    },
    {"name": "Óculos de Sol", "description": "Proteção UV400, armação em acetato.", "price": "149.90", "stock": 0},
]


async def _upsert_user(db: AsyncSession, email: str, password: str, full_name: str, *, is_admin: bool) -> str:
    email = email.strip().lower()
    user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
    if user is None:
        db.add(User(email=email, hashed_password=hash_password(password), full_name=full_name, is_admin=is_admin))
        return "created"
    user.hashed_password = hash_password(password)
    user.is_admin = is_admin
    user.is_active = True
    return "reset"


async def _upsert_products(db: AsyncSession) -> tuple[int, int]:
    created = updated = 0
    for data in SAMPLE_PRODUCTS:
        product = (await db.execute(select(Product).where(Product.name == data["name"]))).scalar_one_or_none()
        if product is None:
            db.add(Product(**{**data, "price": Decimal(data["price"])}))
            created += 1
        else:
            product.is_active = True
            product.stock = max(product.stock, data["stock"])
            updated += 1
    return created, updated


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        admin = await _upsert_user(
            db, settings.DEMO_ADMIN_EMAIL, settings.DEMO_ADMIN_PASSWORD, "Administrador Demo", is_admin=True
        )
        customer = await _upsert_user(
            db, settings.DEMO_CUSTOMER_EMAIL, settings.DEMO_CUSTOMER_PASSWORD, "Cliente Demo", is_admin=False
        )
        created, updated = await _upsert_products(db)
        await db.commit()

    print(f"Demo admin    {settings.DEMO_ADMIN_EMAIL}: {admin}")
    print(f"Demo customer {settings.DEMO_CUSTOMER_EMAIL}: {customer}")
    print(f"Sample products: {created} created, {updated} refreshed")


async def main() -> None:
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
