from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import asyncpg
from loguru import logger
from pgvector.asyncpg import register_vector


async def _configure_connection(connection: asyncpg.Connection) -> None:
    await register_vector(connection)


@dataclass(frozen=True)
class DatabaseSettings:
    dsn: str | None
    connection_kwargs: dict[str, Any]
    command_timeout: float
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

            dsn = None
            connection_kwargs = {
                "host": os.getenv("DB_HOST", "localhost"),
                "port": int(os.getenv("DB_PORT", "5432")),
                "database": os.getenv("DB_NAME", "invoices_rag"),
                "user": os.getenv("DB_USER", "user_y"),
                "password": password,
            }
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
            connection_kwargs = {}

        return cls(
            dsn=dsn,
            connection_kwargs=connection_kwargs,
            command_timeout=command_timeout,
            min_pool_size=int(os.getenv("DB_POOL_MIN_SIZE", "0")),
            max_pool_size=int(os.getenv("DB_POOL_MAX_SIZE", "10")),
        )


class Database:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def connect(cls, settings: DatabaseSettings) -> Database:
        try:
            pool = await asyncpg.create_pool(
                settings.dsn,
                **settings.connection_kwargs,
                min_size=settings.min_pool_size,
                max_size=settings.max_pool_size,
                server_settings={
                    "statement_timeout": str(int(settings.command_timeout * 1000))
                },
                init=_configure_connection,
            )
        except Exception:
            logger.exception("Failed to connect to PostgreSQL")
            raise

        logger.info("PostgreSQL connection pool initialized")
        return cls(pool)

    async def close(self) -> None:
        await self._pool.close()
        logger.info("PostgreSQL connection pool closed")

    async def check_connection(self) -> bool:
        async with self._pool.acquire() as connection:
            has_vector = await connection.fetchval(
                "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )
            if has_vector is None:
                raise RuntimeError("PostgreSQL health query returned no result")
            return bool(has_vector)

