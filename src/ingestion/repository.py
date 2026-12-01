from typing import List, Optional

import psycopg
from psycopg.rows import dict_row

from pgvector.psycopg import register_vector

from src.ingestion.chunker import Chunk


def _get_connection(conn: psycopg.Connection) -> psycopg.Connection:
    register_vector(conn)
    return conn


def save_contract(
    conn: psycopg.Connection,
    contract_number: str,
    inn: str,
    counterparty_name: str,
    description: str,
    source_path: str,
) -> Optional[int]:
    conn = _get_connection(conn)

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            INSERT INTO contracts (contract_number, inn, counterparty_name, description, source_path)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (contract_number) DO NOTHING
            """,
            (contract_number, inn, counterparty_name, description, source_path),
        )

        cur.execute(
            "SELECT id FROM contracts WHERE contract_number = %s",
            (contract_number,),
        )
        row = cur.fetchone()
        conn.commit()
        return row["id"] if row else None


def save_chunks(
    conn: psycopg.Connection,
    contract_id: int,
    chunks: List[Chunk],
    embeddings: List[List[float]],
) -> int:
    if len(chunks) != len(embeddings):
        raise ValueError(
            f"Несовпадение размеров: {len(chunks)} чанков vs {len(embeddings)} эмбеддингов"
        )

    if not chunks:
        return 0

    conn = _get_connection(conn)

    with conn.cursor() as cur:
        for chunk, embedding in zip(chunks, embeddings):
            cur.execute(
                """
                INSERT INTO chunks
                    (chunk_id, contract_id, text, source, page, inn, contract_number, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (chunk_id) DO NOTHING
                """,
                (
                    chunk.chunk_id,
                    contract_id,
                    chunk.text,
                    chunk.source,
                    chunk.page,
                    chunk.inn,
                    chunk.contract_number,
                    embedding,
                ),
            )
        conn.commit()

    return len(chunks)