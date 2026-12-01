import pytest
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from src.ocr.PDF_detector import detect_pdf_type, is_native_pdf

TEST_FILES_DIR = Path(__file__).resolve().parent / "test_files"


def test_detect_native_pdf():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    result = detect_pdf_type(path)
    assert result == "native", f"Ожидался 'native', получен '{result}'"


def test_detect_scan_pdf():
    path = str(TEST_FILES_DIR / "scan_invoice.pdf")
    result = detect_pdf_type(path)
    assert result == "scan", f"Ожидался 'scan', получен '{result}'"


def test_detect_nonexistent_file():
    path = str(TEST_FILES_DIR / "nonexistent.pdf")
    result = detect_pdf_type(path)
    assert result == "scan", "Несуществующий файл должен считаться сканом"


def test_threshold_affects_detection():
    path = str(TEST_FILES_DIR / "native_contract.pdf")
    result = is_native_pdf(path, threshold=10000)
    assert result is False, "При высоком пороге нативный PDF должен считаться сканом"


if __name__ == "__main__":
    test_detect_native_pdf()
    print("test_detect_native_pdf")

    test_detect_scan_pdf()
    print("test_detect_scan_pdf")

    test_detect_nonexistent_file()
    print("test_detect_nonexistent_file")

    test_threshold_affects_detection()
    print("test_threshold_affects_detection")

    print("\nВсе 4 теста пройдены!")
