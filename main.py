import httpx

from src.ocr.PDF_detector import detect_pdf_type
from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan
from src.ocr.extracted_page import get_full_text
from src.ocr.invoice_parser import parse_invoice

OLLAMA_HOST = "http://localhost:11434"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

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


def process_pdf(path: str) -> None:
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

if __name__ == "__main__":
    # models_test()
    # extract_test()
    process_pdf(NATIVE_PDF)
    process_pdf(SCAN_PDF)
    process_pdf(LONG_NATIVE_PDF)
    process_pdf(LONG_SCAN_PDF)