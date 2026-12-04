from typing import Optional

import psycopg
from psycopg.rows import dict_row

from pgvector.psycopg import register_vector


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
