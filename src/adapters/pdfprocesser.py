import os
from pathlib import Path

import httpx
import psycopg

from matching.matcher import verify_invoice_path
from models.api import IngestResponse
from rag.retriever import get_embeddings, get_vector_store
from tests.check import _ingest_single_file

OLLAMA_HOST = e if (e := os.getenv("OLLAMA_HOST")) is not None else "http://localhost:11434"
LLM_MODEL = e if (e := os.getenv("LLM_MODEL")) is not None else "qwen3.5:9b"
EMBED_MODEL = e if (e := os.getenv("EMBED_MODEL")) is not None else "bge-m3"

DATABASE_URL = e if (e := os.getenv("DATABASE_URL")) is not None else "postgresql://user_y:1234@localhost:5433/invoices_rag"
PGVECTOR_CONN_STRING = e if (e := os.getenv("PGVECTOR_CONN_STRING")) is not None else "postgresql+psycopg://user_y:1234@localhost:5433/invoices_rag"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

class PDFProcessor:
    @staticmethod
    async def contract_process(contract_path: Path) -> IngestResponse:
        embeddings = get_embeddings(OLLAMA_HOST, EMBED_MODEL)
        vector_store = get_vector_store(PGVECTOR_CONN_STRING, embeddings)
    
        with psycopg.connect(DATABASE_URL) as conn:
            res = _ingest_single_file(conn, vector_store, contract_path)

        if res is None:
            return IngestResponse(contract_id=-1, chunks_count=-1)
        else:
            return IngestResponse(contract_id=res[0], chunks_count=res[1])

    @staticmethod
    async def invoce_precess(invoice_path: Path, top_k: int) -> str:
        print(invoice_path.name)

        return verify_invoice_path(
                OLLAMA_HOST, LLM_MODEL,
                OLLAMA_HOST, EMBED_MODEL, PGVECTOR_CONN_STRING, DATABASE_URL,
                str(invoice_path), TIMEOUTS,
                top_k=top_k
            )