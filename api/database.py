from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger
from pgvector.psycopg import register_vector_async
from psycopg import AsyncConnection
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool


async def _configure_connection(connection: AsyncConnection[Any]) -> None:
    await register_vector_async(connection)


@dataclass(frozen=True)
class DatabaseSettings:
    conninfo: str
    min_pool_size: int = 0
    max_pool_size: int = 10

    @classmethod
    def from_env(cls) -> DatabaseSettings:
        command_timeout = float(os.getenv("DB_COMMAND_TIMEOUT", "30"))
        password_file = os.getenv("DB_PASSWORD_FILE")

        if password_file:
            password = Path(password_file).read_text(encoding="utf-8").rstrip("\r\n")
            if not password:
                raise ValueError(f"Database password file is empty: {password_file}")

            conninfo = make_conninfo(
                host=os.getenv("DB_HOST", "localhost"),
                port=int(os.getenv("DB_PORT", "5432")),
                dbname=os.getenv("DB_NAME", "invoices_rag"),
                user=os.getenv("DB_USER", "user_y"),
                password=password,
            )
        else:
            dsn = os.getenv("DATABASE_URL")
            if not dsn:
                raise RuntimeError(
                    "Set DB_PASSWORD_FILE or DATABASE_URL to configure PostgreSQL"
                )
            if dsn.startswith("postgresql+"):
                raise ValueError(
                    "DATABASE_URL must use a PostgreSQL scheme, such as postgresql://"
                )
            conninfo = dsn

        conninfo = make_conninfo(
            conninfo,
            options=f"-c statement_timeout={int(command_timeout * 1000)}",
        )
        return cls(
            conninfo=conninfo,
            min_pool_size=int(os.getenv("DB_POOL_MIN_SIZE", "0")),
            max_pool_size=int(os.getenv("DB_POOL_MAX_SIZE", "10")),
        )


class Database:
    def __init__(self, pool: AsyncConnectionPool[Any]) -> None:
        self._pool = pool

    @classmethod
    async def connect(cls, settings: DatabaseSettings) -> Database:
        pool: AsyncConnectionPool[Any] = AsyncConnectionPool(
            conninfo=settings.conninfo,
            min_size=settings.min_pool_size,
            max_size=settings.max_pool_size,
            kwargs={"row_factory": dict_row},
            configure=_configure_connection,
            open=False,
        )
        try:
            await pool.open(wait=True)
        except Exception:
            await pool.close()
            logger.exception("Failed to connect to PostgreSQL")
            raise

        logger.info("PostgreSQL connection pool initialized")
        return cls(pool)

    async def close(self) -> None:
        await self._pool.close()
        logger.info("PostgreSQL connection pool closed")

    async def check_connection(self) -> bool:
        async with self._pool.connection() as connection:
            cursor = await connection.execute(
                "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
            row = await cursor.fetchone()
            if row is None:
                raise RuntimeError("PostgreSQL health query returned no result")
            return bool(row["exists"])

