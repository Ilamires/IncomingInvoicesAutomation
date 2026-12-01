from .extracted_page import ExtractedPage
from pathlib import Path

import pymupdf
import easyocr
import numpy as np

_reader = easyocr.Reader(['ru'], gpu=True)


def extract_text_scan(path: str, dpi: int = 150) -> list[ExtractedPage]:
    if not Path(path).exists():
        raise FileNotFoundError(f"PDF не найден: {path}")

    try:
        doc = pymupdf.open(path)
        pages = []
        for page_num in range(doc.page_count):
            page = doc[page_num]

            zoom = dpi / 72
            mat = pymupdf.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)

            img_np = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)

            result = _reader.readtext(img_np)

            if result:
                lines = sorted(result, key=lambda line: (line[0][0][1], line[0][0][0]))
                text = "\n".join(line[1] for line in lines)
            else:
                text = ""

            pages.append(ExtractedPage(page_number=page_num + 1, text=text))

        doc.close()
        return pages
    except pymupdf.FileDataError as e:
        print(f"Предупреждение: не удалось прочитать PDF {path}: {e}")
        return []