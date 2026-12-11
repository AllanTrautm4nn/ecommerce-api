from app.core.config import settings
from app.scripts.seed import SAMPLE_PRODUCTS, seed


async def test_seed_is_idempotent_and_logins_work(client):
    await seed()
    await seed()  # running twice must not duplicate anything

    r = await client.get("/products", params={"page_size": 100})
    assert r.json()["total"] == len(SAMPLE_PRODUCTS)

    for email, password, is_admin in (
        (settings.DEMO_ADMIN_EMAIL, settings.DEMO_ADMIN_PASSWORD, True),
        (settings.DEMO_CUSTOMER_EMAIL, settings.DEMO_CUSTOMER_PASSWORD, False),
    ):
        r = await client.post("/auth/token", data={"username": email, "password": password})
        assert r.status_code == 200, r.text
        me = await client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
        assert me.json()["is_admin"] is is_admin


def test_database_url_is_normalized_to_asyncpg():
    from app.core.config import Settings

    s = Settings(DATABASE_URL="postgres://u:p@h:5432/db", SECRET_KEY="x" * 40)
    assert s.DATABASE_URL == "postgresql+asyncpg://u:p@h:5432/db"
