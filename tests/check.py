import re
from pathlib import Path

import httpx
import psycopg

from src.ocr.PDF_detector import detect_pdf_type
from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan
from src.ocr.extracted_page import get_full_text
from src.ocr.invoice_parser import parse_invoice
from src.ingestion.parser import parse_contract_pdf
from src.ingestion.chunker import chunk_pages
from src.ingestion.repository import save_contract
from src.rag.retriever import (
    get_embeddings,
    get_vector_store,
    add_chunks_to_store,
    build_hybrid_retriever,
)
from src.matching.matcher import verify_invoice_path

OLLAMA_HOST = "http://localhost:11434"
LLM_MODEL = "qwen3.5:9b"
EMBED_MODEL = "bge-m3"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

DATABASE_URL = "postgresql://user_y:1234@localhost:5433/invoices_rag"
PGVECTOR_CONN_STRING = "postgresql+psycopg://user_y:1234@localhost:5433/invoices_rag"

DOCUMENTS_DIR = "documents"

NATIVE_PDF = "test_files/native_contract.pdf"
SCAN_PDF = "test_files/scan_invoice.pdf"
LONG_NATIVE_PDF = "test_files/long_contract.pdf"
LONG_SCAN_PDF = "test_files/long_scan.pdf"


def models_test():
    r = httpx.post(
        f"{OLLAMA_HOST}/api/generate",
        json={
            "model": LLM_MODEL,
            "prompt": "Реши уравнение: 3x + 7 = 22. Ответь одной строкой.",
            "stream": False,
        },
        timeout=TIMEOUTS,
    )
    print("LLM ответ:", r.json()["response"].strip())

    embeddings = get_embeddings(OLLAMA_HOST, EMBED_MODEL)
    vec = embeddings.embed_query("тестовое предложение для эмбеддинга")
    print(f"Размерность: {len(vec)}")
    print(f"Первые 3 значения: {vec[:3]}")
    print(
        "\nOK: обе модели работают"
        if len(vec) == 1024
        else f"\nВНИМАНИЕ: ожидалась размерность 1024, получена {len(vec)}"
    )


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
    invoice = parse_invoice(OLLAMA_HOST, LLM_MODEL, text, TIMEOUTS)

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


def ingest_demo():
    files = [Path(LONG_NATIVE_PDF), Path(LONG_SCAN_PDF)]

    embeddings = get_embeddings(OLLAMA_HOST, EMBED_MODEL)
    vector_store = get_vector_store(PGVECTOR_CONN_STRING, embeddings)

    with psycopg.connect(DATABASE_URL) as conn:
        for path in files:
            _ingest_single_file(conn, vector_store, path)

    print("\nИнжест завершён")

# TODO договоры
def ingest_documents_folder(folder_path: str = DOCUMENTS_DIR):
    folder = Path(folder_path)
    if not folder.exists():
        print(f"Папка {folder_path} не найдена")
        return

    pdf_files = sorted(folder.glob("*.pdf"))
    if not pdf_files:
        print(f"В папке {folder_path} нет PDF-файлов")
        return

    print(f"Найдено {len(pdf_files)} документов в {folder_path}")

    embeddings = get_embeddings(OLLAMA_HOST, EMBED_MODEL)
    vector_store = get_vector_store(PGVECTOR_CONN_STRING, embeddings)

    with psycopg.connect(DATABASE_URL) as conn:
        for path in pdf_files:
            _ingest_single_file(conn, vector_store, path)

    print("\nИнжест завершён")


def search_for_invoice(invoice_path: str, top_k: int = 5):
    path = Path(invoice_path)
    if not path.exists():
        print(f"Файл {invoice_path} не найден")
        return

    print(f"Обработка чека: {invoice_path}")

    pdf_type = detect_pdf_type(str(path))

    if pdf_type == "native":
        pages = extract_text_native(str(path))
    else:
        pages = extract_text_scan(str(path))

    text = get_full_text(pages)
    invoice = parse_invoice(OLLAMA_HOST, LLM_MODEL, text, TIMEOUTS)

    print(f"Тип: {pdf_type}")
    print(f"Номер счёта: {invoice.invoice_number}")
    print(f"ИНН: {invoice.inn}")
    print(f"Сумма: {invoice.total_amount}")

    query = f"Договор с ИНН {invoice.inn} на сумму {invoice.total_amount} рублей"
    print(f"\nЗапрос к ретриверу: {query}")

    embeddings = get_embeddings(OLLAMA_HOST, EMBED_MODEL)
    retriever = build_hybrid_retriever(
        PGVECTOR_CONN_STRING, DATABASE_URL, embeddings, top_k=top_k
    )
    docs = retriever.invoke(query)

    if not docs:
        print("\nРезультатов не найдено")
        return

    print(f"\nНайдено {len(docs)} документов:")
    for i, doc in enumerate(docs, start=1):
        m = doc.metadata
        print(f"\n--- Результат #{i} ---")
        print(f"Договор: {m['contract_number']}")
        print(f"ИНН: {m['inn']}")
        print(f"Источник: {m['source']}, стр. {m['page']}")
        print(f"Текст: {doc.page_content[:200]}...")


#TODO: чеки
def verify_invoice(invoice_path: str, top_k: int = 3):
    path = Path(invoice_path)
    if not path.exists():
        print(f"Файл {invoice_path} не найден")
        return

    report = verify_invoice_path(
        OLLAMA_HOST, LLM_MODEL,
        OLLAMA_HOST, EMBED_MODEL, PGVECTOR_CONN_STRING, DATABASE_URL,
        str(path), TIMEOUTS,
        top_k=top_k
    )

    print()
    print(report)


def main_menu():
    while True:
        print("\nДоступные команды:")
        print("  1. models_test       — проверить работу LLM и эмбеддера")
        print("  2. extract_test      — извлечь текст из тестовых PDF")
        print("  3. process_pdf       — извлечь атрибуты из одного PDF")
        print("  4. ingest_demo       — инжест long_contract + long_scan")
        print("  5. ingest_folder     — инжест всех PDF из папки")
        print("  6. search_invoice    — гибридный поиск по чеку (LangChain retriever)")
        print("  7. verify_invoice    — сверка чека с базой договоров (вердикт LLM)")
        print("  0. exit              — выход")

        choice = input("\nВыберите команду: ").strip()

        if choice == "1":
            models_test()

        elif choice == "2":
            extract_test()

        elif choice == "3":
            path = input("Путь к PDF: ").strip()
            if path:
                process_pdf(path)
            else:
                print("Путь не указан")

        elif choice == "4":
            ingest_demo()

        elif choice == "5":
            folder = input(f"Папка с документами [{DOCUMENTS_DIR}]: ").strip()
            if not folder:
                folder = DOCUMENTS_DIR
            ingest_documents_folder(folder)

        elif choice == "6":
            path = input("Путь к чеку: ").strip()
            if not path:
                print("Путь не указан")
                continue
            top_k_str = input("Количество результатов (top_k) [5]: ").strip()
            top_k = int(top_k_str) if top_k_str else 5
            search_for_invoice(path, top_k)

        elif choice == "7":
            path = input("Путь к чеку: ").strip()
            if not path:
                print("Путь не указан")
                continue
            top_k_str = input("Сколько похожих договоров показывать (top_k) [3]: ").strip()
            top_k = int(top_k_str) if top_k_str else 3
            verify_invoice(path, top_k)

        elif choice == "0":
            print("Выход")
            break

        else:
            print("Неизвестная команда")


if __name__ == "__main__":
    main_menu()
