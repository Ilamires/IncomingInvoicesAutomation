import pytest
from pathlib import Path
from src.ocr.extracted_page import get_full_text
from src.ocr.native_extractor import extract_text_native, ExtractedPage


TEST_FILES_DIR = Path(__file__).resolve().parent.parent / "test_files"


def test_extract_text_from_native_pdf():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    pages = extract_text_native(path)
    assert len(pages) >= 1, "Нативный PDF должен содержать хотя бы одну страницу"
    assert pages[0].page_number == 1, "Нумерация страниц начинается с 1"
    assert len(pages[0].text) > 50, "Текст должен быть содержательным"


def test_extract_text_preserves_content():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    pages = extract_text_native(path)
    full_text = get_full_text(pages)
    assert "Ромашка" in full_text, "Текст должен содержать название контрагента"
    assert "7700000000" in full_text, "Текст должен содержать ИНН"


def test_extract_text_nonexistent_file():
    path = str(TEST_FILES_DIR / "nonexistent.pdf")
    with pytest.raises(FileNotFoundError):
        extract_text_native(path)


def test_get_full_text_joins_pages():
    pages = [
        ExtractedPage(page_number=1, text="Первая страница"),
        ExtractedPage(page_number=2, text="Вторая страница"),
    ]
    result = get_full_text(pages)
    assert "Первая страница\n\nВторая страница" == result


if __name__ == "__main__":
    test_extract_text_from_native_pdf()
    print("test_extract_text_from_native_pdf")

    test_extract_text_preserves_content()
    print("test_extract_text_preserves_content")

    test_extract_text_nonexistent_file()
    print("test_extract_text_nonexistent_file")

    test_get_full_text_joins_pages()
    print("test_get_full_text_joins_pages")

    print("\nВсе 4 теста пройдены!")