#!/bin/sh
set -e

python - <<'PY'
import asyncio
import os

import asyncpg

host = os.getenv("DB_HOST", "db")
port = int(os.getenv("DB_PORT", "5432"))
user = os.getenv("DB_USER", "postgres")
password = os.getenv("DB_PASSWORD", "postgres")
database = os.getenv("DB_NAME", "wallets")


async def wait_for_db() -> None:
    for attempt in range(1, 61):
        try:
            connection = await asyncpg.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=database,
            )
            await connection.close()
            print("Database is ready.")
            return
        except Exception as error:
            print(f"Waiting for database ({attempt}/60): {error}")
            await asyncio.sleep(2)

    raise RuntimeError("Database is not available after 120 seconds")


asyncio.run(wait_for_db())
PY

alembic upgrade head
exec uvicorn src.main:app --host 0.0.0.0 --port "${PORT:-8000}"
