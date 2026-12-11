"""Application entry point: `uvicorn app.main:app`."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from redis.exceptions import RedisError
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.core.exceptions import register_exception_handlers
from app.core.redis import redis_client
from app.services.auth.routes import router as auth_router
from app.services.orders.routes import router as orders_router
from app.services.products.routes import router as products_router

STATIC_DIR = Path(__file__).parent / "static"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

TAGS_METADATA = [
    {"name": "auth", "description": "Registration, login and token refresh (JWT)."},
    {"name": "products", "description": "Product catalog. Reading is public; writing requires an admin."},
    {"name": "orders", "description": "Order placement and lifecycle. Requires authentication."},
    {"name": "system", "description": "Health checks."},
]


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # The schema is managed by Alembic (`alembic upgrade head`), not created here.
    yield
    await redis_client.aclose()
    await engine.dispose()


DESCRIPTION = """
Modular e-commerce REST API built with **FastAPI**, **PostgreSQL** and **Redis**.

**How to try it:** click **Authorize**, type an e-mail in `username` and the password, then use any endpoint.
"""

if settings.SEED_DEMO_DATA:
    DESCRIPTION += f"""
| Demo profile | E-mail (`username`) | Password |
|---|---|---|
| Admin | `{settings.DEMO_ADMIN_EMAIL}` | `{settings.DEMO_ADMIN_PASSWORD}` |
| Customer | `{settings.DEMO_CUSTOMER_EMAIL}` | `{settings.DEMO_CUSTOMER_PASSWORD}` |
"""

app = FastAPI(
    title=settings.APP_NAME,
    description=DESCRIPTION,
    swagger_ui_parameters={"persistAuthorization": True, "displayRequestDuration": True, "tryItOutEnabled": True},
    version=settings.APP_VERSION,
    lifespan=lifespan,
    openapi_tags=TAGS_METADATA,
    docs_url="/docs",
    redoc_url="/redoc",
)

if settings.CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

register_exception_handlers(app)

app.include_router(auth_router)
app.include_router(products_router)
app.include_router(orders_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["system"])
async def health() -> JSONResponse:
    """Liveness/readiness check. Returns 503 if the database is unreachable."""
    checks: dict[str, str] = {}
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:
        checks["database"] = "unavailable"
    try:
        await redis_client.ping()
        checks["redis"] = "ok"
    except (RedisError, OSError):
        checks["redis"] = "unavailable"

    healthy = checks["database"] == "ok"
    return JSONResponse(
        status_code=status.HTTP_200_OK if healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "ok" if healthy else "degraded", "version": settings.APP_VERSION, "checks": checks},
    )
