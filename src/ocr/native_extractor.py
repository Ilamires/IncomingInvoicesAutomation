from .extracted_page import ExtractedPage
from pathlib import Path

import pymupdf


def extract_text_native(path: str) -> list[ExtractedPage]:
    if not Path(path).exists():
        raise FileNotFoundError(f"PDF не найден: {path}")

    try:
        doc = pymupdf.open(path)
        pages = []
        for page_num in range(doc.page_count):
            page = doc[page_num]
            text = page.get_text().strip()
            pages.append(ExtractedPage(page_number=page_num + 1, text=text))
        doc.close()
        return pages
    except pymupdf.FileDataError as e:
        print(f"Предупреждение: не удалось прочитать PDF {path}: {e}")
        return []

