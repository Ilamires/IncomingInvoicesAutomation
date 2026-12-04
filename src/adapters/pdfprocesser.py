import os
import re
from pathlib import Path

import httpx
import psycopg

from ingestion.chunker import chunk_pages
from ingestion.parser import parse_contract_pdf
from ingestion.repository import save_contract
from matching.matcher import verify_invoice_path
from models.api import IngestResponse
from ocr.extracted_page import get_full_text
from rag.retriever import add_chunks_to_store, get_embeddings, get_vector_store

OLLAMA_HOST = e if (e := os.getenv("OLLAMA_HOST")) is not None else "http://localhost:11434"
LLM_MODEL = e if (e := os.getenv("LLM_MODEL")) is not None else "qwen3.5:9b"
EMBED_MODEL = e if (e := os.getenv("EMBED_MODEL")) is not None else "bge-m3"

DATABASE_URL = e if (e := os.getenv("DATABASE_URL")) is not None else "postgresql://user_y:1234@localhost:5433/invoices_rag"
PGVECTOR_CONN_STRING = e if (e := os.getenv("PGVECTOR_CONN_STRING")) is not None else "postgresql+psycopg://user_y:1234@localhost:5433/invoices_rag"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

def _extract_description(text: str) -> str:
    match = re.search(r"Предмет:\s*([^\n]+)", text)
    if match:
        return match.group(1).strip()
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return lines[0] if lines else "Договор"

def _extract_counterparty(text: str) -> str:
    match = re.search(r"(?:Поставщик|Покупатель):\s*([^\n,;]+)", text)
    return match.group(1).strip() if match else "Неизвестно"

def _extract_contract_number(text: str) -> str:
    match = re.search(r"№\s*(\S+)", text)
    return match.group(1) if match else "unknown"

def _ingest_single_file(conn, vector_store, path: Path) -> tuple[int, int] | None:
    print(f"\nОбработка: {path}")

    pages = parse_contract_pdf(str(path))
    print(f"  Страниц: {len(pages)}")

    text = get_full_text(pages)

    contract_number = _extract_contract_number(text)
    inn_match = re.search(r"ИНН[:\s]+(\d{10,12})", text)
    inn = inn_match.group(1) if inn_match else "unknown"
    counterparty_name = _extract_counterparty(text)
    description = _extract_description(text)

    print(f"  Контракт: {contract_number}, ИНН: {inn}")
    print(f"  Контрагент: {counterparty_name}")
    print(f"  Описание: {description}")

    chunks = chunk_pages(
        pages=pages,
        source=str(path),
        inn=inn,
        contract_number=contract_number,
    )
    print(f"  Чанков: {len(chunks)}")

    if not chunks:
        print("  Нет чанков, пропускаем")
        return

    contract_id = save_contract(
        conn,
        contract_number=contract_number,
        inn=inn,
        counterparty_name=counterparty_name,
        description=description,
        source_path=str(path),
    )
    print(f"  Contract ID: {contract_id}")

    count = add_chunks_to_store(vector_store, chunks)
    print(f"  Сохранено чанков: {count}")

    return contract_id if (contract_id is not None) else -1, count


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