import asyncio
import os
from pathlib import Path

import pytest
import pytest_asyncio
from alembic import command
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

PROJECT_ROOT = Path(__file__).resolve().parents[1]
os.environ["ENV_FILE"] = ".env.test"

from src.config import settings
from src.db import db_helper
from src.main import app


def _quote_ident(identifier: str) -> str:
    return f'"{identifier.replace(chr(34), chr(34) * 2)}"'


def _validate_test_environment() -> None:
    env_file = os.getenv("ENV_FILE")
    if env_file != ".env.test":
        raise RuntimeError("Tests must run only with ENV_FILE=.env.test")

    env_path = PROJECT_ROOT / env_file
    if not env_path.exists():
        raise RuntimeError(f"Missing required test env file: {env_path}")

    db_name = settings.db_name.lower()
    if "test" not in db_name:
        raise RuntimeError(
            "Refusing to recreate database because DB_NAME in .env.test does not contain 'test'"
        )


async def _recreate_test_database() -> None:
    url = make_url(settings.db_url)
    test_db_name = url.database
    if not test_db_name:
        raise RuntimeError("Database name is required")

    admin_db = os.getenv("TEST_DB_ADMIN_DB", "postgres")
    admin_url = url.set(database=admin_db)
    admin_engine = create_async_engine(
        admin_url.render_as_string(hide_password=False),
        isolation_level="AUTOCOMMIT",
    )

    quoted_db = _quote_ident(test_db_name)
    terminate_stmt = text(
        "SELECT pg_terminate_backend(pid) "
        "FROM pg_stat_activity "
        "WHERE datname = :db_name AND pid <> pg_backend_pid()"
    )

    async with admin_engine.connect() as connection:
        await connection.execute(terminate_stmt, {"db_name": test_db_name})
        await connection.execute(text(f"DROP DATABASE IF EXISTS {quoted_db}"))
        await connection.execute(text(f"CREATE DATABASE {quoted_db}"))

    await admin_engine.dispose()


def _run_migrations() -> None:
    alembic_config = Config(str(PROJECT_ROOT / "alembic.ini"))
    command.upgrade(alembic_config, "head")


@pytest.fixture(scope="session", autouse=True)
def _prepare_test_database() -> None:
    _validate_test_environment()
    asyncio.run(_recreate_test_database())
    _run_migrations()


@pytest_asyncio.fixture(autouse=True)
async def _clean_wallets_table(_prepare_test_database: None):
    async with db_helper.session_factory() as session:
        await session.execute(text("TRUNCATE TABLE wallets"))
        await session.commit()


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
    ) as async_client:
        yield async_client
