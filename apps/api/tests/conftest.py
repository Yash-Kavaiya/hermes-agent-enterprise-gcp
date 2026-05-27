"""Shared fixtures for API tests."""
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import create_app
from app.models import Base, get_db, Employee, EmployeeRole
from app.config import settings

TEST_DB = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine(TEST_DB, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db: AsyncSession):
    app = create_app()

    async def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    settings.auto_provision_employees = True

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def employee_user(db: AsyncSession) -> Employee:
    emp = Employee(email="emp@example.com", display_name="Alice Employee", role=EmployeeRole.employee)
    db.add(emp)
    await db.commit()
    await db.refresh(emp)
    return emp


@pytest_asyncio.fixture
async def senior_user(db: AsyncSession) -> Employee:
    emp = Employee(email="senior@example.com", display_name="Bob Senior", role=EmployeeRole.senior)
    db.add(emp)
    await db.commit()
    await db.refresh(emp)
    return emp


@pytest_asyncio.fixture
async def manager_user(db: AsyncSession) -> Employee:
    emp = Employee(email="mgr@example.com", display_name="Carol Manager", role=EmployeeRole.manager)
    db.add(emp)
    await db.commit()
    await db.refresh(emp)
    return emp
