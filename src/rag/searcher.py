from dataclasses import dataclass
from typing import List, Optional

import psycopg
from psycopg.rows import dict_row

from pgvector.psycopg import register_vector

from src.ingestion.embedder import embed_texts


RRF_K = 60


@dataclass(frozen=True)
class SearchResult:
    chunk_id: str
    text: str
    source: str
    page: int
    inn: str
    contract_number: str
    score: float


def _dense_search(
    cur: psycopg.Cursor,
    query_embedding: List[float],
    top_k: int,
    filter_inn: Optional[str],
) -> List[dict]:
    if filter_inn:
        cur.execute(
            """
            SELECT c.chunk_id, c.text, c.page,
                   ct.inn, ct.contract_number, ct.source_path AS source,
                   1 - (c.embedding <=> %s::vector) AS score
            FROM chunks c
            JOIN contracts ct ON c.contract_id = ct.id
            WHERE ct.inn = %s
            ORDER BY c.embedding <=> %s::vector
            LIMIT %s
            """,
            (query_embedding, filter_inn, query_embedding, top_k),
        )
    else:
        cur.execute(
            """
            SELECT c.chunk_id, c.text, c.page,
                   ct.inn, ct.contract_number, ct.source_path AS source,
                   1 - (c.embedding <=> %s::vector) AS score
            FROM chunks c
            JOIN contracts ct ON c.contract_id = ct.id
            ORDER BY c.embedding <=> %s::vector
            LIMIT %s
            """,
            (query_embedding, query_embedding, top_k),
        )
    return [dict(row) for row in cur.fetchall()]


def _sparse_search(
    cur: psycopg.Cursor,
    query_text: str,
    top_k: int,
    filter_inn: Optional[str],
) -> List[dict]:
    if filter_inn:
        cur.execute(
            """
            SELECT c.chunk_id, c.text, c.page,
                   ct.inn, ct.contract_number, ct.source_path AS source,
                   ts_rank(to_tsvector('russian', c.text), plainto_tsquery('russian', %s)) AS score
            FROM chunks c
            JOIN contracts ct ON c.contract_id = ct.id
            WHERE to_tsvector('russian', c.text) @@ plainto_tsquery('russian', %s)
              AND ct.inn = %s
            ORDER BY score DESC
            LIMIT %s
            """,
            (query_text, query_text, filter_inn, top_k),
        )
    else:
        cur.execute(
            """
            SELECT c.chunk_id, c.text, c.page,
                   ct.inn, ct.contract_number, ct.source_path AS source,
                   ts_rank(to_tsvector('russian', c.text), plainto_tsquery('russian', %s)) AS score
            FROM chunks c
            JOIN contracts ct ON c.contract_id = ct.id
            WHERE to_tsvector('russian', c.text) @@ plainto_tsquery('russian', %s)
            ORDER BY score DESC
            LIMIT %s
            """,
            (query_text, query_text, top_k),
        )
    return [dict(row) for row in cur.fetchall()]


def _rrf_merge(
    dense_results: List[dict],
    sparse_results: List[dict],
    top_k: int,
) -> List[SearchResult]:
    scores: dict[str, float] = {}
    best_row: dict[str, dict] = {}

    for rank, row in enumerate(dense_results, start=1):
        cid = row["chunk_id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (RRF_K + rank)
        best_row[cid] = row

    for rank, row in enumerate(sparse_results, start=1):
        cid = row["chunk_id"]
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (RRF_K + rank)
        best_row[cid] = row

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

    return [
        SearchResult(
            chunk_id=cid,
            text=best_row[cid]["text"],
            source=best_row[cid]["source"],
            page=best_row[cid]["page"],
            inn=best_row[cid]["inn"],
            contract_number=best_row[cid]["contract_number"],
            score=score,
        )
        for cid, score in ranked
    ]


def hybrid_search(
    conn: psycopg.Connection,
    query: str,
    top_k: int = 5,
    filter_inn: Optional[str] = None,
) -> List[SearchResult]:
    register_vector(conn)

    query_embedding = embed_texts([query])[0]

    with conn.cursor(row_factory=dict_row) as cur:
        dense = _dense_search(cur, query_embedding, top_k * 2, filter_inn)
        sparse = _sparse_search(cur, query, top_k * 2, filter_inn)

    return _rrf_merge(dense, sparse, top_k)