"""
Pytest global fixtures and isolated async test database setup.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import AsyncGenerator

import asyncpg
import pytest
import pytest_asyncio
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import pool, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from alembic import command
from app.config import settings
from app.core.cache import _expiry_tracker, _memory_cache
from app.core.rate_limit import _memory_counters
from app.deps import get_db
from app.main import app
from app.services.geocoding import clear_geocoding_cache
from app.services.place_service import clear_place_id_cache


def _test_db_url() -> str:
    """Derives the dedicated test database URL from settings.database_url."""
    base, _, db_name = settings.database_url.rpartition("/")
    if not db_name.endswith("_test"):
        return f"{base}/{db_name}_test"
    return settings.database_url


TEST_DATABASE_URL = _test_db_url()

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    poolclass=pool.NullPool,
)
test_session_factory = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def _ensure_test_db() -> None:
    admin_url = (
        TEST_DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://").rpartition("/")[0]
        + "/postgres"
    )
    test_db_name = TEST_DATABASE_URL.rpartition("/")[2]
    conn = await asyncpg.connect(admin_url)
    try:
        exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1", test_db_name
        )
        if not exists:
            await conn.execute(f'CREATE DATABASE "{test_db_name}"')
    finally:
        await conn.close()


@pytest.fixture(scope="session", autouse=True)
def prepare_test_database() -> None:
    """Ensures the test database exists and is migrated to Alembic head."""
    asyncio.run(_ensure_test_db())
    backend_dir = Path(__file__).resolve().parent.parent
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("path_separator", "os")

    # Temporarily override settings.database_url for alembic env.py
    orig_url = settings.database_url
    settings.database_url = TEST_DATABASE_URL
    try:
        command.upgrade(alembic_cfg, "head")
    finally:
        settings.database_url = orig_url


@pytest_asyncio.fixture(autouse=True)
async def clean_test_tables(request) -> AsyncGenerator[None, None]:
    """Truncates mutable tables between API tests for full isolation."""
    # Skip DB cleanup for pure unit/engine tests that don't touch the DB
    if "tests\\engine" in str(request.fspath) or "tests/engine" in str(request.fspath):
        yield
        return

    _memory_counters.clear()
    _memory_cache.clear()
    _expiry_tracker.clear()
    clear_geocoding_cache()
    clear_place_id_cache()
    async with test_engine.begin() as conn:
        await conn.execute(
            text(
                "TRUNCATE TABLE match_results, daily_readings, chart_readings, dasha_periods, chart_snapshots, calc_settings, "
                "birth_profiles, refresh_tokens, users, places RESTART IDENTITY CASCADE"
            )
        )
    yield
    _memory_counters.clear()
    _memory_cache.clear()
    _expiry_tracker.clear()
    clear_geocoding_cache()
    clear_place_id_cache()


@pytest_asyncio.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Provides an async test HTTP client bound to FastAPI with test DB override."""

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with test_session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
