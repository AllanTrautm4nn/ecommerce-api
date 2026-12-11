import uuid


async def test_only_admin_can_create_product(client, user_headers):
    payload = {"name": "Mug", "price": "12.00", "stock": 3}
    assert (await client.post("/products", json=payload)).status_code == 401
    assert (await client.post("/products", json=payload, headers=user_headers)).status_code == 403


async def test_create_and_get_product(client, make_product):
    product = await make_product(name="Mug", price="12.90", stock=3)
    assert product["price"] == "12.90"
    r = await client.get(f"/products/{product['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Mug"


async def test_invalid_product_payloads(client, admin_headers):
    for payload in (
        {"name": "", "price": "1.00"},
        {"name": "X", "price": "0"},
        {"name": "X", "price": "-5"},
        {"name": "X", "price": "1.001"},
        {"name": "X", "price": "1.00", "stock": -1},
    ):
        r = await client.post("/products", json=payload, headers=admin_headers)
        assert r.status_code == 422, payload


async def test_invalid_and_unknown_ids(client):
    assert (await client.get("/products/not-a-uuid")).status_code == 422
    assert (await client.get(f"/products/{uuid.uuid4()}")).status_code == 404


async def test_list_search_sort_and_pagination(client, make_product):
    await make_product(name="Blue pen", price="3.00")
    await make_product(name="Red pen", price="2.00")
    await make_product(name="Stapler", price="20.00")
    await make_product(name="100% cotton", price="9.00")

    r = await client.get("/products", params={"search": "pen", "sort": "price"})
    body = r.json()
    assert body["total"] == 2
    assert [p["name"] for p in body["items"]] == ["Red pen", "Blue pen"]

    # LIKE wildcards in the search term are treated literally
    r = await client.get("/products", params={"search": "%"})
    assert [p["name"] for p in r.json()["items"]] == ["100% cotton"]

    r = await client.get("/products", params={"page": 2, "page_size": 3})
    body = r.json()
    assert body["pages"] == 2 and len(body["items"]) == 1


async def test_deactivated_product_is_hidden(client, admin_headers, make_product):
    product = await make_product()
    r = await client.patch(f"/products/{product['id']}", json={"is_active": False}, headers=admin_headers)
    assert r.status_code == 200
    assert (await client.get(f"/products/{product['id']}")).status_code == 404
    assert (await client.get("/products")).json()["total"] == 0


async def test_update_ignores_null_for_required_fields(client, admin_headers, make_product):
    product = await make_product(name="Original")
    r = await client.patch(f"/products/{product['id']}", json={"name": None, "price": "99.99"}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["name"] == "Original"
    assert r.json()["price"] == "99.99"


async def test_stock_adjustment(client, admin_headers, make_product):
    product = await make_product(stock=5)
    url = f"/products/{product['id']}/stock"
    r = await client.patch(url, json={"quantity": 3}, headers=admin_headers)
    assert r.json()["stock"] == 8
    r = await client.patch(url, json={"quantity": -10}, headers=admin_headers)
    assert r.status_code == 422
    r = await client.get(f"/products/{product['id']}")
    assert r.json()["stock"] == 8
