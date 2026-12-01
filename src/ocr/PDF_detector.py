import pymupdf


def is_native_pdf(path: str, threshold: int = 50) -> bool:
    try:
        doc = pymupdf.open(path)
        text = ""
        for page_num in range(doc.page_count):
            text += doc[page_num].get_text()
        doc.close()

        if len(text.strip()) < threshold:
            return False

        readable_chars = sum(
            1 for c in text
            if c.isalnum() or c.isspace() or c in '.,;:!?-()[]{}'
        )
        readable_ratio = readable_chars / len(text) if text else 0

        return readable_ratio > 0.7

    except Exception:
        return False


def detect_pdf_type(path: str) -> str:
    return "native" if is_native_pdf(path) else "scan"