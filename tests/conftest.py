from pathlib import Path

import pytest
from dotenv import dotenv_values
from httpx import ASGITransport, AsyncClient
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
async def db_session():
    config = dotenv_values(PROJECT_ROOT / ".env.test")
    database_url = config.get("TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured")

    if make_url(database_url).database != "performance_test":
        raise RuntimeError("Only performance_test database is allowed")

    engine = create_async_engine(database_url)

    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        async with engine.connect() as connection:
            transaction = await connection.begin()

            session_factory = async_sessionmaker(
                bind=connection,
                expire_on_commit=False,
                join_transaction_mode="create_savepoint",
            )

            try:
                async with session_factory() as session:
                    yield session
            finally:
                await transaction.rollback()

    finally:
        await engine.dispose()


@pytest.fixture
async def client(db_session):

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport, base_url="http://test", follow_redirects=True
        ) as test_client:
            yield test_client

    finally:
        app.dependency_overrides.pop(get_db, None)
