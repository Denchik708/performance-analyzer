from uuid import uuid4

import pytest


@pytest.fixture
async def user(client):
    payload = {"name": "Order Test User", "email": f"{uuid4()}@example.com"}

    response = await client.post("/users/", json=payload)

    assert response.status_code in (200, 201)

    return response.json()


@pytest.fixture
async def product(client):
    payload = {
        "name": "Order Test Product",
        "description": "Product for order testing",
        "price": 100.0,
        "category": "Electronics",
    }

    response = await client.post("/products/", json=payload)

    assert response.status_code in (200, 201)

    return response.json()


@pytest.fixture
async def order(client, user, product):
    payload = {"user_id": user["id"], "product_id": product["id"], "quantity": 3}

    response = await client.post("/orders/", json=payload)

    assert response.status_code in (200, 201)

    return response.json()


async def test_create_order(client, user, product):
    payload = {"user_id": user["id"], "product_id": product["id"], "quantity": 5}

    response = await client.post("/orders/", json=payload)

    assert response.status_code in (200, 201)

    data = response.json()

    assert "id" in data
    assert data["user_id"] == user["id"]
    assert data["product_id"] == product["id"]
    assert data["quantity"] == 5
    assert float(data["total_price"]) == 500.0
    assert data["status"] == "pending"
    assert "created_at" in data


async def test_get_order(client, order):
    response = await client.get(f"/orders/{order['id']}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == order["id"]
    assert data["user_id"] == order["user_id"]
    assert data["product_id"] == order["product_id"]
    assert data["quantity"] == order["quantity"]


async def test_get_nonexistent_order(client):
    response = await client.get("/orders/2147483647")

    assert response.status_code == 404


async def test_get_orders(client, order):
    response = await client.get("/orders/", params={"limit": 10, "offset": 0})

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)

    assert any(item["id"] == order["id"] for item in data)


async def test_filter_orders_by_user(client, order):
    response = await client.get("/orders/", params={"user_id": order["user_id"]})

    assert response.status_code == 200

    data = response.json()

    assert any(item["id"] == order["id"] for item in data)

    assert all(item["user_id"] == order["user_id"] for item in data)


async def test_filter_orders_by_status(client, order):
    response = await client.get("/orders/", params={"status": "pending"})

    assert response.status_code == 200

    data = response.json()

    assert any(item["id"] == order["id"] for item in data)

    assert all(item["status"] == "pending" for item in data)


async def test_filter_orders_completed(client, order):
    response = await client.get("/orders/", params={"status": "completed"})

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("quantity", [0, -1])
async def test_create_order_invalid_quantity(client, user, product, quantity):
    payload = {"user_id": user["id"], "product_id": product["id"], "quantity": quantity}

    response = await client.post("/orders/", json=payload)

    assert response.status_code == 422


async def test_create_order_nonexistent_user(client, product):
    payload = {"user_id": 2147483647, "product_id": product["id"], "quantity": 1}

    response = await client.post("/orders/", json=payload)

    assert response.status_code == 404


async def test_create_order_nonexistent_product(client, user):
    payload = {"user_id": user["id"], "product_id": 2147483647, "quantity": 1}

    response = await client.post("/orders/", json=payload)

    assert response.status_code == 404


async def test_filter_orders_invalid_status(client):
    response = await client.get("/orders/", params={"status": "invalid_status"})

    assert response.status_code == 422
