from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import asyncpg
from loguru import logger

from src.models.db import (
    Chunk,
    Contract,
    ContractCreate,
    InvoiceRecord,
)
from src.models.domain import Invoice


def _encode_vector(value: Sequence[float]) -> str:
    return f"[{','.join(str(item) for item in value)}]"


def _decode_vector(value: str) -> list[float]:
    return [float(item) for item in value.strip("[]").split(",") if item]


async def _initialize_connection(connection: asyncpg.Connection) -> None:
    await connection.set_type_codec(
        "vector",
        schema="public",
        encoder=_encode_vector,
        decoder=_decode_vector,
        format="text",
    )


@dataclass(frozen=True)
class DatabaseSettings:
    dsn: str = "postgresql://user_y:1234@localhost:5432/invoices_rag"
    min_pool_size: int = 0
    max_pool_size: int = 10
    command_timeout: float = 30.0

    @classmethod
    def from_env(cls) -> DatabaseSettings:
        dsn = os.getenv(
            "DATABASE_URL",
            "postgresql://user_y:1234@localhost:5432/invoices_rag",
        )
        # Also accept the SQLAlchemy-style URL currently used in docker-compose.
        dsn = dsn.replace("postgresql+asyncpg://", "postgresql://", 1)
        return cls(
            dsn=dsn,
            min_pool_size=int(os.getenv("DB_POOL_MIN_SIZE", "0")),
            max_pool_size=int(os.getenv("DB_POOL_MAX_SIZE", "10")),
            command_timeout=float(os.getenv("DB_COMMAND_TIMEOUT", "30")),
        )


class Database:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    @classmethod
    async def connect(cls, settings: DatabaseSettings) -> Database:
        try:
            pool = await asyncpg.create_pool(
                dsn=settings.dsn,
                min_size=settings.min_pool_size,
                max_size=settings.max_pool_size,
                command_timeout=settings.command_timeout,
                init=_initialize_connection,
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
            return await connection.fetchval(
                "SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector')"
            )

    async def fetch(self, query: str, *args: Any) -> list[asyncpg.Record]:
        async with self._pool.acquire() as connection:
            return await connection.fetch(query, *args)

    async def fetchrow(self, query: str, *args: Any) -> asyncpg.Record | None:
        async with self._pool.acquire() as connection:
            return await connection.fetchrow(query, *args)

    async def execute(self, query: str, *args: Any) -> str:
        async with self._pool.acquire() as connection:
            return await connection.execute(query, *args)

    async def create_contract(self, contract: ContractCreate) -> Contract:
        row = await self.fetchrow(
            """
            INSERT INTO contracts (
                contract_number, inn, counterparty_name, description, source_path
            )
            VALUES ($1, $2, $3, $4, $5)
            RETURNING id, contract_number, inn, counterparty_name,
                      description, source_path, created_at
            """,
            contract.contract_number,
            contract.inn,
            contract.counterparty_name,
            contract.description,
            contract.source_path,
        )
        if row is None:
            raise RuntimeError("Contract insert returned no row")
        return Contract.model_validate(dict(row))

    async def get_contract(self, contract_id: int) -> Contract | None:
        row = await self.fetchrow(
            """
            SELECT id, contract_number, inn, counterparty_name,
                   description, source_path, created_at
            FROM contracts
            WHERE id = $1
            """,
            contract_id,
        )
        return Contract.model_validate(dict(row)) if row is not None else None

    async def insert_chunks(self, chunks: Sequence[Chunk]) -> None:
        if not chunks:
            return

        async with self._pool.acquire() as connection, connection.transaction():
            await connection.executemany(
                """
                    INSERT INTO chunks (
                        chunk_id, contract_id, text, source, page,
                        inn, contract_number, embedding
                    )
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                    """,
                [
                    (
                        chunk.chunk_id,
                        chunk.contract_id,
                        chunk.text,
                        chunk.source,
                        chunk.page,
                        chunk.inn,
                        chunk.contract_number,
                        chunk.embedding,
                    )
                    for chunk in chunks
                ],
            )

    async def create_invoice(
        self,
        invoice: Invoice,
        source_path: str,
    ) -> InvoiceRecord:
        row = await self.fetchrow(
            """
            INSERT INTO invoices (invoice_number, inn, total_amount, source_path)
            VALUES ($1, $2, $3, $4)
            RETURNING id, invoice_number, inn, total_amount, source_path, created_at
            """,
            invoice.invoice_number,
            invoice.inn,
            invoice.total_amount,
            source_path,
        )
        if row is None:
            raise RuntimeError("Invoice insert returned no row")
        return InvoiceRecord.model_validate(dict(row))


