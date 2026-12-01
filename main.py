import httpx

from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan

OLLAMA_HOST = "http://localhost:11434"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

NATIVE_PDF = "tests/test_files/native_contract.pdf"
SCAN_PDF = "tests/test_files/scan_invoice.pdf"

def test_models():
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


def test_extract():
    for page in extract_text_native(NATIVE_PDF):
        print(f"--- Страница {page.page_number} ---")
        print(page.text)

    for page in extract_text_scan(SCAN_PDF):
        print(f"--- Страница {page.page_number} ---")
        print(page.text)


if __name__ == "__main__":
    # test_models()
    test_extract()