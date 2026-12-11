import pytest

from app.core import rate_limit
from app.core.config import settings
from tests.conftest import PASSWORD


async def test_register_returns_user_without_password(client):
    r = await client.post(
        "/auth/register", json={"email": "Maria@Example.com", "password": PASSWORD, "full_name": "  Maria  "}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "maria@example.com"
    assert body["full_name"] == "Maria"
    assert body["is_admin"] is False
    assert "password" not in body and "hashed_password" not in body


async def test_register_duplicate_email_is_conflict(client):
    payload = {"email": "dup@example.com", "password": PASSWORD, "full_name": "Dup"}
    assert (await client.post("/auth/register", json=payload)).status_code == 201
    payload["email"] = "DUP@example.com"
    r = await client.post("/auth/register", json=payload)
    assert r.status_code == 409


@pytest.mark.parametrize("password", ["short1", "onlyletters", "12345678901", "a1" * 40])
async def test_register_rejects_weak_passwords(client, password):
    r = await client.post("/auth/register", json={"email": "x@example.com", "password": password, "full_name": "X Y"})
    assert r.status_code == 422


async def test_login_with_wrong_password(client, user_headers):
    r = await client.post("/auth/login", json={"email": "customer@example.com", "password": "Wrong-pass1"})
    assert r.status_code == 401
    r = await client.post("/auth/login", json={"email": "nobody@example.com", "password": "Wrong-pass1"})
    assert r.status_code == 401


async def test_me_requires_token(client, user_headers):
    assert (await client.get("/auth/me")).status_code == 401
    r = await client.get("/auth/me", headers=user_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "customer@example.com"


async def test_refresh_flow_and_token_types(client, user_headers):
    login = (await client.post("/auth/login", json={"email": "customer@example.com", "password": PASSWORD})).json()

    # A refresh token must not be accepted as an access token...
    r = await client.get("/auth/me", headers={"Authorization": f"Bearer {login['refresh_token']}"})
    assert r.status_code == 401
    # ...and an access token must not be accepted as a refresh token.
    r = await client.post("/auth/refresh", json={"refresh_token": login["access_token"]})
    assert r.status_code == 401

    r = await client.post("/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


async def test_garbage_token_is_rejected(client):
    r = await client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401


class _FakePipeline:
    def __init__(self, store):
        self.store, self.ops = store, []

    def incr(self, key):
        self.ops.append(key)

    def expire(self, *args, **kwargs):
        pass

    async def execute(self):
        key = self.ops[0]
        self.store[key] = self.store.get(key, 0) + 1
        return [self.store[key], True]


class _FakeRedis:
    def __init__(self):
        self.store = {}

    def pipeline(self):
        return _FakePipeline(self.store)

    async def delete(self, key):
        self.store.pop(key, None)


async def test_login_rate_limit(client, user_headers, monkeypatch):
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(rate_limit, "redis_client", _FakeRedis())
    bad = {"email": "customer@example.com", "password": "Wrong-pass1"}
    for _ in range(settings.LOGIN_RATE_LIMIT_ATTEMPTS):
        assert (await client.post("/auth/login", json=bad)).status_code == 401
    assert (await client.post("/auth/login", json=bad)).status_code == 429


async def test_swagger_form_login(client, user_headers):
    form = {"username": "Customer@Example.com", "password": PASSWORD}
    r = await client.post("/auth/token", data=form)
    assert r.status_code == 200
    token = r.json()["access_token"]
    assert (await client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})).status_code == 200

    assert (await client.post("/auth/token", data={"username": "not-an-email", "password": "x"})).status_code == 401
