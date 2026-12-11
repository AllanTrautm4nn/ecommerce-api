# 🛒 E-commerce API

[Português](README.md) · **English**

A modular REST API for e-commerce built with **FastAPI**, **PostgreSQL** and **Redis**, designed to be scalable, secure and easy to maintain.

## 🔗 Try it now

| | |
|---|---|
| **Live demo** | https://ecommerce-api-rsy4.onrender.com/docs |
| **Admin** | `admin@demo.com` / `Admin@1234` |
| **Customer** | `cliente@demo.com` / `Cliente@1234` |

1. Open the demo link and click **Authorize**.
2. Type the e-mail in `username` and the password (leave `client_id` and `client_secret` empty).
3. Use any endpoint with **Try it out → Execute**.

> The demo runs on Render's free plan: the first request after a while idle may take up to a minute.

📘 Full walkthrough (Portuguese): [Project manual](docs/MANUAL.md)

<p align="center">
  <img src="docs/images/02-swagger.png" alt="Interactive docs (Swagger)" width="49%">
  <img src="docs/images/03-authorize.png" alt="Logging in with the Authorize button" width="49%">
</p>
<p align="center">
  <img src="docs/images/04-criar-pedido.png" alt="Placing an order" width="49%">
  <img src="docs/images/01-pagina-inicial.png" alt="API landing page" width="49%">
</p>

---

## 📑 Contents

- [Features](#-features)
- [Tech stack](#-tech-stack)
- [Architecture](#️-architecture)
- [Running](#️-running)
- [Environment variables](#-environment-variables)
- [Authentication and roles](#-authentication-and-roles)
- [Endpoints](#-endpoints)
- [Order flow](#-order-flow)
- [Errors](#-errors)
- [Tests and quality](#-tests-and-quality)
- [Deploying to Render](#️-deploying-to-render)
- [Database migrations](#️-database-migrations)
- [Architecture decisions](#-architecture-decisions)

---

## 📦 Features

- ✅ JWT authentication with access and refresh tokens (token types are enforced)
- ✅ Login rate limiting per IP + e-mail (Redis)
- ✅ **Customer** and **admin** roles, with ready-made demo accounts
- ✅ Log in straight from Swagger's **Authorize** button (OAuth2 password flow)
- ✅ Public catalog with pagination, search and sorting
- ✅ Product and stock management restricted to admins
- ✅ Order creation in an **atomic transaction** with row locking (no overselling, even under concurrent requests)
- ✅ Validated status flow and cancellation with restock
- ✅ Money stored as `Decimal` / `NUMERIC(12,2)` (no rounding errors)
- ✅ Database migrations with Alembic
- ✅ Health check for database and Redis
- ✅ Landing page with API status, plus OpenAPI docs (Swagger and ReDoc)
- ✅ Automated tests and GitHub Actions CI

---

## 🚀 Tech stack

| Technology | Purpose |
|---|---|
| **FastAPI** | Async REST framework |
| **PostgreSQL 16** | Relational database |
| **Redis 7** | Login rate limiting (and groundwork for future queues/cache) |
| **SQLAlchemy 2 (async)** | Async ORM |
| **Alembic** | Schema migrations |
| **Pydantic v2** | Data and settings validation |
| **PyJWT + bcrypt** | JWT tokens and password hashing |
| **Docker / Docker Compose** | Containers |
| **Pytest + Ruff** | Tests and linting |

---

## 🏗️ Architecture

Each domain (auth, products, orders) lives in its own module with **models**, **schemas**, **service** (business rules) and **routes** (HTTP layer).

```
ecommerce-api/
├── app/
│   ├── core/
│   │   ├── config.py        # Settings (Pydantic Settings)
│   │   ├── database.py      # Async SQLAlchemy engine and session
│   │   ├── deps.py          # Dependencies: current user, admin
│   │   ├── exceptions.py    # Domain errors and global handlers
│   │   ├── models.py        # Mixins (UUID, timestamps)
│   │   ├── rate_limit.py    # Redis-backed rate limiter
│   │   ├── redis.py         # Redis client
│   │   └── security.py      # JWT and password hashing
│   ├── services/
│   │   ├── auth/            # Register, login, refresh, /me
│   │   ├── products/        # Catalog and stock
│   │   └── orders/          # Orders and lifecycle
│   ├── scripts/
│   │   ├── create_admin.py  # Creates or promotes an admin
│   │   └── seed.py          # Demo data (admin, customer, products)
│   ├── static/              # Landing page
│   ├── models.py            # Registry of all models (Alembic)
│   └── main.py              # FastAPI application
├── migrations/              # Alembic migrations
├── docs/                    # Manual and screenshots
├── tests/                   # Automated tests
├── .github/workflows/ci.yml # Lint + tests
├── Dockerfile
├── docker-compose.yml           # Base (production)
├── docker-compose.override.yml  # Development tweaks (reload, ports)
├── docker-entrypoint.sh         # Migrations, demo data and API start
└── render.yaml                  # Render deployment (Blueprint)
```

---

## ⚙️ Running

### With Docker (recommended)

Prerequisites: Docker and Docker Compose.

```bash
git clone https://github.com/AllanTrautm4nn/ecommerce-api.git
cd ecommerce-api

cp .env.example .env
# Generate a key and set it as SECRET_KEY in .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"

docker compose up --build
```

Migrations are applied automatically when the container starts. With `SEED_DEMO_DATA=true` (the `.env.example` default), the demo admin, the demo customer and 10 sample products are created too.

- Landing page: http://localhost:8000
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Create your own admin or reload the demo data:

```bash
docker compose exec api python -m app.scripts.create_admin --email admin@shop.com --name "Admin"
docker compose exec api python -m app.scripts.seed
```

For production, use only the base file (no reload, database and Redis not exposed):

```bash
docker compose -f docker-compose.yml up -d --build
```

### Without Docker

Prerequisites: Python 3.12+, PostgreSQL and Redis running.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env                 # point DATABASE_URL/REDIS_URL to localhost and set SECRET_KEY
alembic upgrade head
python -m app.scripts.seed           # optional: demo data
uvicorn app.main:app --reload
```

---

## 🔧 Environment variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | — (required) | PostgreSQL URL (`postgresql+asyncpg://...`) |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis URL |
| `SECRET_KEY` | — (required) | JWT signing key, **at least 32 characters** |
| `ENVIRONMENT` | `development` | `development`, `test` or `production` |
| `DB_ECHO` | `false` | Log generated SQL |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `CORS_ORIGINS` | `[]` | JSON list of allowed origins, e.g. `["http://localhost:3000"]` |
| `RATE_LIMIT_ENABLED` | `true` | Turns login rate limiting on/off |
| `LOGIN_RATE_LIMIT_ATTEMPTS` | `5` | Attempts allowed per window |
| `LOGIN_RATE_LIMIT_WINDOW_SECONDS` | `60` | Window length in seconds |
| `SEED_DEMO_DATA` | `false` | Create demo accounts and products on startup (Docker) |
| `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` | `admin@demo.com` / `Admin@1234` | Demo admin account |
| `DEMO_CUSTOMER_EMAIL` / `DEMO_CUSTOMER_PASSWORD` | `cliente@demo.com` / `Cliente@1234` | Demo customer account |

The application refuses to start if `SECRET_KEY` is missing, too short or still the example value. `postgres://` / `postgresql://` URLs (as provided by Render) are switched to the `asyncpg` driver automatically.

---

## 🔐 Authentication and roles

1. `POST /auth/register` creates a **customer** account.
2. `POST /auth/login` returns an `access_token` and a `refresh_token`.
3. Send the access token in the `Authorization: Bearer <token>` header. In Swagger, just click **Authorize** and enter the e-mail (`username` field) and password: the token is fetched and sent for you.
4. When it expires, call `POST /auth/refresh` with the refresh token.

**Password rules:** 8 to 72 characters, with letters and at least one number or symbol.

**Admins** are created with the `app.scripts.create_admin` script (there is no public admin sign-up).

| Action | Public | Customer | Admin |
|---|:-:|:-:|:-:|
| Browse catalog | ✅ | ✅ | ✅ |
| Create/edit products and stock | | | ✅ |
| Place orders, view and cancel own orders | | ✅ | ✅ |
| View all orders and change status | | | ✅ |

---

## 🔌 Endpoints

### Auth
| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/auth/register` | Public | Create user |
| POST | `/auth/login` | Public | Log in (JSON) and get tokens |
| POST | `/auth/token` | Public | Form login (used by the Authorize button) |
| POST | `/auth/refresh` | Public | Refresh tokens |
| GET | `/auth/me` | Authenticated | Current user profile |

### Products
| Method | Endpoint | Access | Description |
|---|---|---|---|
| GET | `/products` | Public | Paginated list (`page`, `page_size`, `search`, `sort`) |
| GET | `/products/{id}` | Public | Active product details |
| POST | `/products` | Admin | Create product |
| PATCH | `/products/{id}` | Admin | Update product (`is_active=false` hides it from the catalog) |
| PATCH | `/products/{id}/stock` | Admin | Add (positive) or remove (negative) stock |

`sort` values: `name`, `price`, `created_at` (prefix with `-` for descending, e.g. `-price`).

### Orders
| Method | Endpoint | Access | Description |
|---|---|---|---|
| POST | `/orders` | Authenticated | Place order and reserve stock |
| GET | `/orders` | Authenticated | List own orders (admins see all); `status` filter |
| GET | `/orders/{id}` | Authenticated | Order details |
| POST | `/orders/{id}/cancel` | Order owner | Cancel a pending order and restock |
| PATCH | `/orders/{id}/status` | Admin | Change status following the allowed flow |

### System
| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Landing page with status |
| GET | `/health` | Checks database and Redis (HTTP 503 if the database is down) |

### Example

```bash
# Log in
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "maria@example.com", "password": "S3nha-forte"}'

# Place an order
curl -X POST http://localhost:8000/orders \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"items": [{"product_id": "<uuid>", "quantity": 2}]}'
```

Money values are returned as strings with two decimal places (e.g. `"59.90"`) to keep full precision.

---

## 🔄 Order flow

```
pending ──► confirmed ──► shipped ──► delivered
   │            │
   └────────────┴──► cancelled  (stock returned)
```

- Customers can cancel while the order is `pending`.
- Admins can cancel while it is `pending` or `confirmed`.
- Any other transition returns **422**.
- Repeated lines for the same product are merged into one.
- Product name and price are copied into the order, preserving history.

---

## ❗ Errors

Every error response has the shape:

```json
{ "detail": "Descriptive message" }
```

| Code | When |
|---|---|
| 401 | Missing, invalid or expired token; invalid credentials |
| 403 | Not allowed (e.g. customer on an admin route) or inactive user |
| 404 | Resource not found (or another user's order) |
| 409 | E-mail already registered |
| 422 | Invalid data or business rule violated (insufficient stock, invalid status transition) |
| 429 | Too many login attempts |
| 500 | Unexpected error (details only in the logs) |

---

## 🧪 Tests and quality

```bash
pip install -r requirements-dev.txt
pytest                 # uses a temporary SQLite database, no external services needed
ruff check . && ruff format --check .
```

To run the tests against PostgreSQL:

```bash
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ecommerce_test pytest
```

The `.github/workflows/ci.yml` workflow runs lint and tests on every push and pull request.

---

## ☁️ Deploying to Render

`render.yaml` creates everything at once on the free plan: the API (Docker), PostgreSQL and Redis (Key Value).

1. Push the code to GitHub.
2. In Render: **New → Blueprint**, pick the repository and confirm.
3. Wait for the build. `SECRET_KEY` is generated automatically, migrations run and the demo data is created.

---

## 🗄️ Database migrations

The schema is versioned with Alembic (the application no longer creates tables on startup).

```bash
alembic upgrade head                              # apply migrations
alembic revision --autogenerate -m "description"  # new migration after changing models
alembic downgrade -1                              # undo the last one
```

> **Existing 1.0 database:** the schema changed (money types, foreign keys, new columns). For a demo environment, the simplest path is to recreate the database and run `alembic upgrade head`.

---

## 🧠 Architecture decisions

**Why one module per domain?**
Each domain evolves independently. Adding a new one (e.g. payments) does not require touching the others. Splitting `routes` (HTTP) from `service` (rules) makes testing and reuse easier.

**Why PostgreSQL + Redis?**
PostgreSQL stores persistent relational data. Redis backs the login rate limiter and is ready for async queues (e.g. confirmation e-mails). If Redis goes down, rate limiting is skipped instead of locking every user out.

**Why a transaction with `SELECT ... FOR UPDATE`?**
Creating the order and decrementing stock must succeed or fail together. Row locking stops two concurrent orders from selling the same unit; products are always locked in the same order to avoid deadlocks.

**Why `Decimal` instead of `float`?**
`float` accumulates rounding errors (`0.1 + 0.2 != 0.3`). Money is stored as `NUMERIC(12,2)` and computed with `Decimal`.

**Why async SQLAlchemy?**
FastAPI is async-first; a sync ORM would block the event loop.

---

## 👨‍💻 Author

**Allan Trautmann**
[GitHub](https://github.com/AllanTrautm4nn) · [LinkedIn](#)

---

## 📄 License

MIT
