import pytest
from pathlib import Path

from src.ingestion.parser import parse_contract_pdf


TEST_FILES_DIR = Path(__file__).resolve().parent.parent / "test_files"


def test_parse_native_contract():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    pages = parse_contract_pdf(path)
    assert len(pages) >= 1, "Договор должен содержать хотя бы одну страницу"
    assert pages[0].page_number == 1, "Нумерация страниц начинается с 1"
    assert len(pages[0].text) > 50, "Текст должен быть содержательным"


def test_parse_scan_contract():
    path = str(TEST_FILES_DIR / "scan_invoice.pdf")
    pages = parse_contract_pdf(path)
    assert len(pages) >= 1, "Скан должен содержать хотя бы одну страницу"
    assert len(pages[0].text) > 10, "OCR должен распознать текст"


def test_parse_nonexistent_file():
    path = str(TEST_FILES_DIR / "nonexistent.pdf")
    with pytest.raises(FileNotFoundError):
        parse_contract_pdf(path)


def test_parse_preserves_page_order():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    pages = parse_contract_pdf(path)
    page_numbers = [p.page_number for p in pages]
    assert page_numbers == sorted(page_numbers), "Страницы должны быть отсортированы"


if __name__ == "__main__":
    test_parse_native_contract()
    print("test_parse_native_contract")

    test_parse_scan_contract()
    print("test_parse_scan_contract")

    test_parse_nonexistent_file()
    print("test_parse_nonexistent_file")

    test_parse_preserves_page_order()
    print("test_parse_preserves_page_order")

    print("\nВсе 4 теста пройдены!")