import pytest
from pathlib import Path

from src.ingestion.chunker import chunk_pages
from src.ingestion.parser import parse_contract_pdf
from src.ocr.extracted_page import ExtractedPage


TEST_FILES_DIR = Path(__file__).resolve().parent.parent / "test_files"

PHRASE = "Договор поставки предусматривает обязательство сторон."


def make_pages() -> list[ExtractedPage]:
    return [ExtractedPage(page_number=1, text=(PHRASE + " ") * 60)]


def test_chunking_preserves_metadata():
    pages = make_pages()
    chunks = chunk_pages(pages, source="doc.pdf", inn="7700000000", contract_number="45/2026")
    assert len(chunks) >= 1
    ids = [c.chunk_id for c in chunks]
    assert len(set(ids)) == len(ids), "chunk_id должны быть уникальными"
    for chunk in chunks:
        assert chunk.source == "doc.pdf"
        assert chunk.inn == "7700000000"
        assert chunk.contract_number == "45/2026"
        assert chunk.page == 1


def test_chunk_size_limit():
    pages = make_pages()
    chunks = chunk_pages(pages, source="doc.pdf", inn="1", contract_number="1",
                         chunk_size=200, chunk_overlap=100)
    for chunk in chunks:
        assert len(chunk.text) <= 200


def test_overlap_duplicates_tail():
    pages = make_pages()
    chunks = chunk_pages(pages, source="doc.pdf", inn="1", contract_number="1",
                         chunk_size=200, chunk_overlap=100)
    assert len(chunks) >= 2
    total_chunked = sum(len(c.text) for c in chunks)
    assert total_chunked > len(pages[0].text), "Overlap должен дублировать часть текста"


def test_empty_pages_skipped():
    pages = [ExtractedPage(page_number=1, text="   ")]
    chunks = chunk_pages(pages, source="doc.pdf", inn="1", contract_number="1")
    assert chunks == []

def test_chunking_on_long_scan():
    path = str(TEST_FILES_DIR / "long_scan.pdf")
    pages = parse_contract_pdf(path)
    total = sum(len(p.text) for p in pages)
    chunks = chunk_pages(pages, source=path, inn="7700000000", contract_number="45/2026")
    assert total > 1000, "Тестовый скан должен быть больше размера чанка"
    assert len(chunks) > 1, "Документ больше чанка — должно быть несколько чанков"
    for chunk in chunks:
        assert len(chunk.text) <= 1000
    assert len({c.page for c in chunks}) >= 2, "Чанки должны покрывать несколько страниц"


if __name__ == "__main__":
    test_chunking_preserves_metadata()
    print("test_chunking_preserves_metadata")

    test_chunk_size_limit()
    print("test_chunk_size_limit")

    test_overlap_duplicates_tail()
    print("test_overlap_duplicates_tail")

    test_empty_pages_skipped()
    print("test_empty_pages_skipped")

    test_chunking_on_long_scan()
    print("test_chunking_on_long_scan")

    print("\nВсе 5 тестов пройдены!")