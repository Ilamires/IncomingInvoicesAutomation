from pathlib import Path

from src.ocr.PDF_detector import detect_pdf_type
from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan
from src.ocr.extracted_page import ExtractedPage


def parse_contract_pdf(path: str, dpi: int = 150) -> list[ExtractedPage]:
    if not Path(path).exists():
        raise FileNotFoundError(f"PDF договора не найден: {path}")

    pdf_type = detect_pdf_type(path)

    if pdf_type == "native":
        return extract_text_native(path)
    else:
        return extract_text_scan(path, dpi=dpi)