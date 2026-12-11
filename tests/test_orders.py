import uuid


async def _stock(client, product_id):
    return (await client.get(f"/products/{product_id}")).json()["stock"]


async def test_create_order_reserves_stock_and_computes_total(client, user_headers, make_product):
    a = await make_product(name="A", price="10.10", stock=5)
    b = await make_product(name="B", price="0.20", stock=5)

    r = await client.post(
        "/orders",
        json={"items": [{"product_id": a["id"], "quantity": 2}, {"product_id": b["id"], "quantity": 3}]},
        headers=user_headers,
    )
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["status"] == "pending"
    assert order["total"] == "20.80"  # exact decimal math, no float rounding
    assert {i["product_name"]: i["subtotal"] for i in order["items"]} == {"A": "20.20", "B": "0.60"}
    assert await _stock(client, a["id"]) == 3
    assert await _stock(client, b["id"]) == 2


async def test_duplicate_lines_are_merged(client, user_headers, make_product):
    p = await make_product(stock=5)
    items = [{"product_id": p["id"], "quantity": 2}, {"product_id": p["id"], "quantity": 3}]
    r = await client.post("/orders", json={"items": items}, headers=user_headers)
    assert r.status_code == 201
    assert len(r.json()["items"]) == 1 and r.json()["items"][0]["quantity"] == 5
    assert await _stock(client, p["id"]) == 0


async def test_merged_quantity_cannot_exceed_stock(client, user_headers, make_product):
    p = await make_product(stock=4)
    items = [{"product_id": p["id"], "quantity": 2}, {"product_id": p["id"], "quantity": 3}]
    r = await client.post("/orders", json={"items": items}, headers=user_headers)
    assert r.status_code == 422
    assert await _stock(client, p["id"]) == 4


async def test_order_is_atomic_on_failure(client, user_headers, make_product):
    ok = await make_product(name="OK", stock=10)
    low = await make_product(name="Low", stock=1)
    items = [{"product_id": ok["id"], "quantity": 2}, {"product_id": low["id"], "quantity": 5}]
    r = await client.post("/orders", json={"items": items}, headers=user_headers)
    assert r.status_code == 422
    assert await _stock(client, ok["id"]) == 10  # rolled back


async def test_invalid_order_payloads(client, user_headers, make_product):
    p = await make_product()
    for payload in (
        {"items": []},
        {"items": [{"product_id": p["id"], "quantity": 0}]},
        {"items": [{"product_id": p["id"], "quantity": -3}]},
    ):
        assert (await client.post("/orders", json=payload, headers=user_headers)).status_code == 422
    r = await client.post(
        "/orders", json={"items": [{"product_id": str(uuid.uuid4()), "quantity": 1}]}, headers=user_headers
    )
    assert r.status_code == 404


async def test_orders_require_auth(client):
    assert (await client.get("/orders")).status_code == 401


async def test_users_only_see_their_own_orders(client, user_headers, other_user_headers, admin_headers, make_product):
    p = await make_product()
    order = (
        await client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 1}]}, headers=user_headers)
    ).json()

    assert (await client.get(f"/orders/{order['id']}", headers=user_headers)).status_code == 200
    assert (await client.get(f"/orders/{order['id']}", headers=other_user_headers)).status_code == 404
    assert (await client.get(f"/orders/{order['id']}", headers=admin_headers)).status_code == 200

    assert (await client.get("/orders", headers=user_headers)).json()["total"] == 1
    assert (await client.get("/orders", headers=other_user_headers)).json()["total"] == 0
    assert (await client.get("/orders", headers=admin_headers)).json()["total"] == 1


async def test_status_flow_is_admin_only_and_validated(client, user_headers, admin_headers, make_product):
    p = await make_product()
    order = (
        await client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 1}]}, headers=user_headers)
    ).json()
    url = f"/orders/{order['id']}/status"

    assert (await client.patch(url, json={"status": "confirmed"}, headers=user_headers)).status_code == 403
    # cannot skip steps
    assert (await client.patch(url, json={"status": "delivered"}, headers=admin_headers)).status_code == 422

    for status in ("confirmed", "shipped", "delivered"):
        r = await client.patch(url, json={"status": status}, headers=admin_headers)
        assert r.status_code == 200 and r.json()["status"] == status

    # a delivered order cannot be cancelled
    assert (await client.patch(url, json={"status": "cancelled"}, headers=admin_headers)).status_code == 422


async def test_customer_cancel_restocks(client, user_headers, other_user_headers, make_product):
    p = await make_product(stock=5)
    order = (
        await client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 3}]}, headers=user_headers)
    ).json()
    assert await _stock(client, p["id"]) == 2

    assert (await client.post(f"/orders/{order['id']}/cancel", headers=other_user_headers)).status_code == 404
    r = await client.post(f"/orders/{order['id']}/cancel", headers=user_headers)
    assert r.status_code == 200 and r.json()["status"] == "cancelled"
    assert await _stock(client, p["id"]) == 5

    # cancelling twice is rejected and does not restock again
    assert (await client.post(f"/orders/{order['id']}/cancel", headers=user_headers)).status_code == 422
    assert await _stock(client, p["id"]) == 5


async def test_admin_cancel_of_confirmed_order_restocks(client, user_headers, admin_headers, make_product):
    p = await make_product(stock=5)
    order = (
        await client.post("/orders", json={"items": [{"product_id": p["id"], "quantity": 2}]}, headers=user_headers)
    ).json()
    url = f"/orders/{order['id']}/status"
    await client.patch(url, json={"status": "confirmed"}, headers=admin_headers)
    # customers can no longer cancel once confirmed
    assert (await client.post(f"/orders/{order['id']}/cancel", headers=user_headers)).status_code == 422
    r = await client.patch(url, json={"status": "cancelled"}, headers=admin_headers)
    assert r.status_code == 200
    assert await _stock(client, p["id"]) == 5
