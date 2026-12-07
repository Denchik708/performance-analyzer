import asyncio
import random
from decimal import Decimal
from uuid import uuid4
from datetime import timezone
from collections.abc import Sequence
from app.models.order import CheckStatus
from faker import Faker
from sqlalchemy import insert, select, Row
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session
from app.models import User, Product, Order

fake = Faker()

categories = [
    "electronics",
    "clothes",
    "furniture",
    "books",
    "sports",
    "cosmetics",
    "food",
    "toys"
]


def generate_users(count: int) -> list[dict[str, str]]:
    users = []

    for _ in range(count):
        users.append({
            "name": fake.name(),
            "email": f"user_{uuid4().hex}@example.com"
        })

    return users

def generate_products(count: int) -> list[dict[str, str | Decimal]]:
    products = []

    for _ in range(count):
        products.append({
            "name": fake.catch_phrase(),
            "description": fake.text(max_nb_chars=200),
            "price": fake.pydecimal(
                left_digits=4,
                right_digits=2,
                positive=True,
                min_value=1
            ),
            "category": random.choice(categories)
        })

    return products

def generate_orders(
    count: int,
    user_ids: list[int],
    products: Sequence[Row]
) -> list[dict]:

    orders = []

    for _ in range(count):
        user_id = random.choice(user_ids)
        product_id, price = random.choice(products)

        quantity = random.randint(1, 10)
        total_price = price * quantity

        status = random.choices(
            [
                CheckStatus.COMPLETED.value,
                CheckStatus.PENDING.value,
                CheckStatus.CANCELLED.value
            ],
            weights=[70, 20, 10],
            k=1
        )[0]

        orders.append({
            "user_id": user_id,
            "product_id": product_id,
            "quantity": quantity,
            "total_price": total_price,
            "status": status,
            "created_at": fake.date_time_between(
                start_date="-1y",
                end_date="now",
                tzinfo=timezone.utc
            )
        })

    return orders


async def seed_users(
    session: AsyncSession,
    count: int,
    batch_size: int = 5000
) -> None:

    for start in range(0, count, batch_size):
        current_batch_size = min(batch_size, count - start)

        users = generate_users(current_batch_size)

        await session.execute(insert(User), users)
        await session.commit()

        print(f"Users created: {start + current_batch_size}/{count}")

async def seed_products(
    session: AsyncSession,
    count: int,
    batch_size: int = 5000
) -> None:

    for start in range(0, count, batch_size):
        current_batch_size = min(batch_size, count - start)

        products = generate_products(current_batch_size)

        await session.execute(insert(Product), products)
        await session.commit()

        print(f"Products created: {start + current_batch_size}/{count}")

async def seed_orders(
    session: AsyncSession,
    count: int,
    batch_size: int = 5000
) -> None:

    result = await session.execute(select(User.id))
    user_ids = list(result.scalars().all())

    result = await session.execute(
        select(Product.id, Product.price)
    )
    products = result.all()

    if not user_ids or not products:
        raise ValueError("Users or products are missing")

    for start in range(0, count, batch_size):
        current_batch_size = min(batch_size, count - start)

        orders = generate_orders(
            current_batch_size,
            user_ids,
            products
        )

        await session.execute(insert(Order), orders)
        await session.commit()

        print(f"Orders created: {start + current_batch_size}/{count}")


async def main() -> None:
    async with async_session() as session:
        await seed_orders(session, count=500000)


if __name__ == "__main__":
    asyncio.run(main())