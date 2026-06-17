from contextlib import asynccontextmanager
from typing import AsyncGenerator
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.database.session import engine
from backend.app.models import Base
from backend.app.api import auth, requests, reviewer

from backend.app.core.config import settings


print("=========================================")
print(f"THE SERVER IS USING SECRET: {settings.GOOGLE_CLIENT_SECRET}")
print("=========================================")

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager that performs database schema creation on startup.
    """
    async with engine.begin() as conn:
        # Create all tables in the database asynchronously
        await conn.run_sync(Base.metadata.create_all)
    yield

app: FastAPI = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# Configure CORS Middleware
if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Register API Routers with standard /api/v1 prefix
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(requests.router, prefix=f"{settings.API_V1_STR}/requests", tags=["requests"])
app.include_router(reviewer.router, prefix=f"{settings.API_V1_STR}/reviewer", tags=["reviewer"])

@app.get("/")
def read_root() -> dict[str, str]:
    """
    Root API health check endpoint.
    """
    return {"status": "healthy", "project": settings.PROJECT_NAME}
