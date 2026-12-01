import re

import httpx
import psycopg

from src.ocr.PDF_detector import detect_pdf_type
from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan
from src.ocr.extracted_page import get_full_text
from src.ocr.invoice_parser import parse_invoice
from src.ingestion.parser import parse_contract_pdf
from src.ingestion.chunker import chunk_pages
from src.ingestion.embedder import embed_texts
from src.ingestion.repository import save_contract, save_chunks


OLLAMA_HOST = "http://localhost:11434"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

DATABASE_URL = "postgresql://user_y:1234@localhost:5433/invoices_rag"

NATIVE_PDF = "tests/test_files/native_contract.pdf"
SCAN_PDF = "tests/test_files/scan_invoice.pdf"
LONG_NATIVE_PDF = "tests/test_files/long_contract.pdf"
LONG_SCAN_PDF = "tests/test_files/long_scan.pdf"


def models_test():
    r = httpx.post(
        f"{OLLAMA_HOST}/api/generate",
        json={
            "model": "qwen3.5:9b",
            "prompt": "Реши уравнение: 3x + 7 = 22. Ответь одной строкой.",
            "stream": False,
        },
        timeout=TIMEOUTS,
    )
    print("LLM ответ:", r.json()["response"].strip())

    r = httpx.post(
        f"{OLLAMA_HOST}/api/embed",
        json={"model": "bge-m3", "input": ["тестовое предложение для эмбеддинга"]},
        timeout=TIMEOUTS,
    )
    vec = r.json()["embeddings"][0]
    print(f"Размерность: {len(vec)}")
    print(f"Первые 3 значения: {vec[:3]}")
    print("\nOK: обе модели работают" if len(vec) == 1024
          else f"\nВНИМАНИЕ: ожидалась размерность 1024, получена {len(vec)}")


def extract_test():
    for page in extract_text_native(NATIVE_PDF):
        print(f"--- Страница {page.page_number} ---")
        print(page.text)

    for page in extract_text_scan(SCAN_PDF):
        print(f"--- Страница {page.page_number} ---")
        print(page.text)


def process_pdf(path: str):
    pdf_type = detect_pdf_type(path)

    if pdf_type == "native":
        pages = extract_text_native(path)
    else:
        pages = extract_text_scan(path)

    text = get_full_text(pages)
    invoice = parse_invoice(text)

    print(f"Файл: {path}")
    print(f"Тип: {pdf_type}")
    print(f"Номер счёта: {invoice.invoice_number}")
    print(f"ИНН: {invoice.inn}")
    print(f"Сумма: {invoice.total_amount}")
    print()


def _extract_counterparty(text: str) -> str:
    match = re.search(r"(?:Поставщик|Покупатель):\s*([^\n,;]+)", text)
    return match.group(1).strip() if match else "Неизвестно"


def _extract_description(text: str) -> str:
    match = re.search(r"Предмет:\s*([^\n]+)", text)
    if match:
        return match.group(1).strip()
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return lines[0] if lines else "Договор"


def ingest_demo():
    files = [LONG_NATIVE_PDF, LONG_SCAN_PDF]

    with psycopg.connect(DATABASE_URL) as conn:
        for path in files:
            print(f"Обработка: {path}")

            pages = parse_contract_pdf(path)
            print(f"  Страниц: {len(pages)}")

            text = get_full_text(pages)
            invoice = parse_invoice(text)

            contract_number = invoice.invoice_number
            inn = invoice.inn
            counterparty_name = _extract_counterparty(text)
            description = _extract_description(text)

            print(f"  Контракт: {contract_number}, ИНН: {inn}")
            print(f"  Контрагент: {counterparty_name}")
            print(f"  Описание: {description}")

            chunks = chunk_pages(
                pages=pages,
                source=path,
                inn=inn,
                contract_number=contract_number,
            )
            print(f"  Чанков: {len(chunks)}")

            if not chunks:
                print("  Нет чанков, пропускаем")
                continue

            texts = [c.text for c in chunks]
            embeddings = embed_texts(texts)
            print(f"  Эмбеддингов: {len(embeddings)}")

            contract_id = save_contract(
                conn,
                contract_number=contract_number,
                inn=inn,
                counterparty_name=counterparty_name,
                description=description,
                source_path=path,
            )
            print(f"  Contract ID: {contract_id}")

            count = save_chunks(conn, contract_id=contract_id, chunks=chunks, embeddings=embeddings)
            print(f"  Сохранено чанков: {count}")
            print()

    print("Инжест завершён")


if __name__ == "__main__":
    # models_test()
    # extract_test()
    # process_pdf(NATIVE_PDF)
    # process_pdf(SCAN_PDF)
    # process_pdf(LONG_NATIVE_PDF)
    # process_pdf(LONG_SCAN_PDF)
    ingest_demo()