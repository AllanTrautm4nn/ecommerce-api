async def test_health_reports_checks(client):
    r = await client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["checks"]["database"] == "ok"
    assert "redis" in body["checks"]


async def test_landing_page_and_docs(client):
    r = await client.get("/")
    assert r.status_code == 200 and "E-commerce API" in r.text
    assert (await client.get("/docs")).status_code == 200
    assert (await client.get("/openapi.json")).status_code == 200
