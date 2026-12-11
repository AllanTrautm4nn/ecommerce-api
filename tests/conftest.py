"""Test fixtures.

By default tests run against a temporary SQLite database, so no external service
is needed. Set TEST_DATABASE_URL to run them against PostgreSQL instead, e.g.:

    TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ecommerce_test pytest
"""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp())
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite+aiosqlite:///{_tmp / 'test.db'}")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["ENVIRONMENT"] = "test"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import update  # noqa: E402

from app.core.database import AsyncSessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base, User  # noqa: E402

PASSWORD = "Str0ng-pass"


@pytest.fixture(scope="session", autouse=True)
async def _schema():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


@pytest.fixture(autouse=True)
async def _clean_tables():
    yield
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _register_and_login(client: AsyncClient, email: str, *, admin: bool = False) -> dict[str, str]:
    r = await client.post("/auth/register", json={"email": email, "password": PASSWORD, "full_name": "Test User"})
    assert r.status_code == 201, r.text
    if admin:
        async with AsyncSessionLocal() as db:
            await db.execute(update(User).where(User.email == email).values(is_admin=True))
            await db.commit()
    r = await client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
async def user_headers(client):
    return await _register_and_login(client, "customer@example.com")


@pytest.fixture
async def other_user_headers(client):
    return await _register_and_login(client, "other@example.com")


@pytest.fixture
async def admin_headers(client):
    return await _register_and_login(client, "admin@example.com", admin=True)


@pytest.fixture
async def make_product(client, admin_headers):
    async def _make(name: str = "Notebook", price: str = "10.50", stock: int = 10) -> dict:
        r = await client.post("/products", json={"name": name, "price": price, "stock": stock}, headers=admin_headers)
        assert r.status_code == 201, r.text
        return r.json()

    return _make
