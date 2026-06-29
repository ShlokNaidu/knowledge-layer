import pytest
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text
from knowledge_service.config.database import db_settings
from knowledge_service.infrastructure.database.models.base import Base
from knowledge_service.infrastructure.uow.sqlalchemy_uow import SQLAlchemyUnitOfWork
from knowledge_service.container.dependencies import container
from knowledge_service.domain.interfaces.uow import UnitOfWork

# Use the same engine setup but we will clear tables after each test
test_engine = create_async_engine(
    db_settings.async_database_uri,
    echo=False,
    pool_size=5,
    max_overflow=5,
)

TestSessionLocal = sessionmaker(
    test_engine, 
    class_=AsyncSession, 
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

async def clear_database(session: AsyncSession):
    # Safely truncate all tables
    await session.execute(text("TRUNCATE TABLE knowledge_links, embeddings, chunks, documents CASCADE;"))
    await session.commit()

@pytest.fixture(scope="function", autouse=True)
async def auto_clear_db():
    async with TestSessionLocal() as session:
        await clear_database(session)
        yield
        await clear_database(session)

@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestSessionLocal() as session:
        yield session

@pytest.fixture(scope="function")
async def uow() -> AsyncGenerator[UnitOfWork, None]:
    uow_instance = SQLAlchemyUnitOfWork(TestSessionLocal)
    yield uow_instance
