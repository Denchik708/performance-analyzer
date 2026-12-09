from uuid import uuid4

import pytest
from sqlalchemy import text


async def test_health(client):
    response = await client.get("/health")

    assert response.status_code == 200


async def test_health_database(client):
    response = await client.get("/health/db")

    assert response.status_code == 200


async def test_create_user(client):
    payload = {"name": "Test User", "email": f"{uuid4()}@example.com"}

    response = await client.post("/users/", json=payload)

    assert response.status_code in (200, 201)

    data = response.json()

    assert "id" in data
    assert data["name"] == payload["name"]
    assert data["email"] == payload["email"]
    assert "created_at" in data


async def test_get_user(client):
    payload = {"name": "Test User", "email": f"{uuid4()}@example.com"}

    create_response = await client.post("/users/", json=payload)

    assert create_response.status_code in (200, 201)

    user_id = create_response.json()["id"]

    response = await client.get(f"/users/{user_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == user_id
    assert data["name"] == payload["name"]
    assert data["email"] == payload["email"]


async def test_get_nonexistent_user(client):
    response = await client.get("/users/2147483647")

    assert response.status_code == 404


async def test_create_duplicate_user(client):
    payload = {"name": "Duplicate User", "email": f"{uuid4()}@example.com"}

    first_response = await client.post("/users/", json=payload)

    assert first_response.status_code in (200, 201)

    second_response = await client.post("/users/", json=payload)

    assert second_response.status_code == 409


async def test_create_user_invalid_email(client):
    payload = {"name": "Test User", "email": "invalid-email"}

    response = await client.post("/users/", json=payload)

    assert response.status_code == 422


async def test_get_users(client):
    payload = {"name": "Test User", "email": f"{uuid4()}@example.com"}

    create_response = await client.post("/users/", json=payload)

    assert create_response.status_code in (200, 201)

    user_id = create_response.json()["id"]

    response = await client.get("/users/", params={"limit": 10, "offset": 0})

    assert response.status_code == 200

    data = response.json()

    assert isinstance(data, list)

    assert any(user["id"] == user_id for user in data)


@pytest.fixture
async def analytics_data(db_session):
    user_result = await db_session.execute(
        text("""
            INSERT INTO users (name, email)
            VALUES (:name, :email)
            RETURNING id
        """),
        {"name": "Analytics User", "email": f"{uuid4()}@example.com"},
    )

    user_id = user_result.scalar_one()

    product_result = await db_session.execute(
        text("""
            INSERT INTO products (name, price, category)
            VALUES (:name, :price, :category)
            RETURNING id
        """),
        {"name": "Analytics Product", "price": 100, "category": "Electronics"},
    )

    product_id = product_result.scalar_one()

    await db_session.execute(
        text("""
            INSERT INTO orders (
                user_id,
                product_id,
                quantity,
                total_price,
                status
            )
            VALUES (
                :user_id,
                :product_id,
                :quantity,
                :total_price,
                :status
            )
        """),
        [
            {
                "user_id": user_id,
                "product_id": product_id,
                "quantity": 2,
                "total_price": 200,
                "status": "completed",
            },
            {
                "user_id": user_id,
                "product_id": product_id,
                "quantity": 1,
                "total_price": 100,
                "status": "pending",
            },
        ],
    )

    await db_session.flush()

    return {"user_id": user_id, "product_id": product_id}


async def test_analytics_summary(client, analytics_data):
    response = await client.get("/analytics/summary")

    assert response.status_code == 200

    data = response.json()

    assert data["total_orders"] == 1
    assert float(data["total_revenue"]) == 200.0
    assert float(data["average_order_value"]) == 200.0


async def test_analytics_top_products(client, analytics_data):
    response = await client.get("/analytics/top-products", params={"limit": 10})

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["product_id"] == analytics_data["product_id"]
    assert data[0]["product_name"] == "Analytics Product"
    assert data[0]["total_quantity"] == 2
    assert float(data[0]["total_revenue"]) == 200.0


async def test_analytics_top_users(client, analytics_data):
    response = await client.get("/analytics/top-users", params={"limit": 10})

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["user_id"] == analytics_data["user_id"]
    assert data[0]["user_name"] == "Analytics User"
    assert data[0]["total_orders"] == 1
    assert float(data[0]["total_spent"]) == 200.0


async def test_analytics_sales_by_category(client, analytics_data):
    response = await client.get("/analytics/sales-by-category")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["category"] == "Electronics"
    assert data[0]["total_orders"] == 1
    assert float(data[0]["total_revenue"]) == 200.0


async def test_analytics_daily_sales(client, analytics_data):
    response = await client.get("/analytics/daily-sales")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["total_orders"] == 1
    assert float(data[0]["total_revenue"]) == 200.0
