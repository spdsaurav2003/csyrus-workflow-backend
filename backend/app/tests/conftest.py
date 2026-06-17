from collections.abc import AsyncGenerator, Generator
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
import httpx

from backend.app.database.session import get_db
from backend.app.models import Base
from backend.app.main import app
from backend.app.core.security import create_access_token
from backend.app.models.user import User

# In-memory SQLite for isolated database testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture
def anyio_backend() -> str:
    """
    Specifies the backend for anyio (in this case, standard asyncio).
    """
    return "asyncio"

@pytest.fixture
async def test_engine() -> AsyncGenerator[any, None]:
    """
    Creates an async engine for in-memory SQLite and initializes the schema.
    """
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def db(test_engine) -> AsyncGenerator[AsyncSession, None]:
    """
    Provides an isolated session wrapped in a transaction that is rolled back after each test.
    """
    async_session = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False
    )
    async with async_session() as session:
        await session.begin()
        yield session
        await session.rollback()

@pytest.fixture(autouse=True)
def override_db(db: AsyncSession) -> Generator[None, None, None]:
    """
    Overrides the FastAPI database dependency with the test session.
    """
    app.dependency_overrides[get_db] = lambda: db
    yield
    app.dependency_overrides.clear()

@pytest.fixture
async def client() -> AsyncGenerator[httpx.AsyncClient, None]:
    """
    Yields an HTTP client connected to the FastAPI app instance.
    """
    async with httpx.AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.fixture
async def test_requester(db: AsyncSession) -> User:
    """
    Provisions a test User with the Requester role.
    """
    user = User(
        name="Test Requester",
        email="requester@example.com",
        google_id="google-requester-id",
        role="Requester"
    )
    db.add(user)
    await db.flush()
    return user

@pytest.fixture
async def test_reviewer(db: AsyncSession) -> User:
    """
    Provisions a test User with the Reviewer role.
    """
    user = User(
        name="Test Reviewer",
        email="reviewer@example.com",
        google_id="google-reviewer-id",
        role="Reviewer"
    )
    db.add(user)
    await db.flush()
    return user

@pytest.fixture
def requester_token(test_requester: User) -> str:
    """
    Generates a valid JWT access token for the test requester.
    """
    return create_access_token(subject=test_requester.id)

@pytest.fixture
def reviewer_token(test_reviewer: User) -> str:
    """
    Generates a valid JWT access token for the test reviewer.
    """
    return create_access_token(subject=test_reviewer.id)

@pytest.fixture
def requester_headers(requester_token: str) -> dict[str, str]:
    """
    Generates authentication headers for the test requester.
    """
    return {"Authorization": f"Bearer {requester_token}"}

@pytest.fixture
def reviewer_headers(reviewer_token: str) -> dict[str, str]:
    """
    Generates authentication headers for the test reviewer.
    """
    return {"Authorization": f"Bearer {reviewer_token}"}
