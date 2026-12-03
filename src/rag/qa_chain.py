import time
from dataclasses import dataclass
from typing import List, Optional

import httpx
import psycopg

from src.rag.searcher import hybrid_search, SearchResult
from src.rag.prompt_builder import build_rag_prompt


@dataclass(frozen=True)
class QAAnswer:
    answer: str
    sources: List[SearchResult]
    latency_ms: float


def call_llm(llm_host: str, llm_model: str, prompt: str, timeouts: httpx.Timeout) -> str:
    response = httpx.post(
        f"{llm_host}/api/generate",
        json={"model": llm_model, "prompt": prompt, "stream": False},
        timeout=timeouts,
    )
    response.raise_for_status()
    return response.json()["response"].strip()


def answer_question(
    llm_host: str,
    llm_model: str,
    embed_host: str,
    embed_model: str,
    conn: psycopg.Connection,
    query: str,
    timeouts: httpx.Timeout,
    top_k: int = 5,
    filter_inn: Optional[str] = None,
) -> QAAnswer:
    start = time.perf_counter()

    results = hybrid_search(embed_host, embed_model, conn, query, timeouts, top_k=top_k, filter_inn=filter_inn)
    prompt = build_rag_prompt(query, results)
    answer = call_llm(llm_host, llm_model, prompt, timeouts)

    latency_ms = (time.perf_counter() - start) * 1000

    return QAAnswer(answer=answer, sources=results, latency_ms=latency_ms)