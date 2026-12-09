import pytest


@pytest.fixture
async def product(client):
    payload = {
        "name": "Test Laptop",
        "description": "Laptop for testing",
        "price": 50000.0,
        "category": "Electronics",
    }

    response = await client.post("/products/", json=payload)

    assert response.status_code in (200, 201)

    return response.json()


async def test_create_product(client):
    payload = {
        "name": "Test Phone",
        "description": "Phone for testing",
        "price": 25000.0,
        "category": "Electronics",
    }

    response = await client.post("/products/", json=payload)

    assert response.status_code in (200, 201)

    data = response.json()

    assert "id" in data
    assert data["name"] == payload["name"]
    assert data["description"] == payload["description"]
    assert float(data["price"]) == payload["price"]
    assert data["category"] == payload["category"]
    assert "created_at" in data


async def test_get_product(client, product):
    response = await client.get(f"/products/{product['id']}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == product["id"]
    assert data["name"] == product["name"]
    assert float(data["price"]) == float(product["price"])


async def test_get_nonexistent_product(client):
    response = await client.get("/products/2147483647")

    assert response.status_code == 404


async def test_get_products(client, product):
    response = await client.get("/products/", params={"limit": 10, "offset": 0})

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)

    assert any(item["id"] == product["id"] for item in data)


async def test_filter_products_by_category(client, product):
    response = await client.get("/products/", params={"category": "Electronics"})

    assert response.status_code == 200

    data = response.json()

    assert any(item["id"] == product["id"] for item in data)

    assert all(item["category"] == "Electronics" for item in data)


async def test_filter_products_unknown_category(client):
    response = await client.get(
        "/products/", params={"category": "NonexistentCategory"}
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("price", [0.0, -100.0])
async def test_create_product_invalid_price(client, price):
    payload = {
        "name": "Invalid Product",
        "description": "Testing validation",
        "price": price,
        "category": "Electronics",
    }

    response = await client.post("/products/", json=payload)

    assert response.status_code == 422


async def test_create_product_missing_name(client):
    payload = {"price": 100.0, "category": "Electronics"}

    response = await client.post("/products/", json=payload)

    assert response.status_code == 422
