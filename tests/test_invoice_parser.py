import pytest

from src.ocr.invoice_parser import parse_invoice
from src.models.domain import Invoice


NATIVE_TEXT = """Договор №45/2026 от 01.12.2026
Поставщик: ООО Ромашка, ИНН 7700000000
Предмет: Поставка канцелярских товаров
Сумма: 50000 рублей"""

SCAN_TEXT = """Счёт &123 от 01.12.2026
Покупатель: ООО Василёк; ИНН 7700000001
Товар: Бумага А4
10 пачек
1
рублей
Итого: 5000"""


def test_parse_invoice_from_native_text():
    invoice = parse_invoice(NATIVE_TEXT)
    assert invoice.invoice_number == "45/2026"
    assert invoice.inn == "7700000000"
    assert invoice.total_amount == 50000.0


def test_parse_invoice_from_ocr_text():
    invoice = parse_invoice(SCAN_TEXT)
    assert "123" in invoice.invoice_number
    assert invoice.inn == "7700000001"
    assert invoice.total_amount == 5000.0


def test_parse_invoice_empty_text():
    with pytest.raises(ValueError, match="Текст чека пуст"):
        parse_invoice("")


def test_parse_invoice_returns_invoice_type():
    invoice = parse_invoice(NATIVE_TEXT)
    assert isinstance(invoice, Invoice)


if __name__ == "__main__":
    test_parse_invoice_from_native_text()
    print("test_parse_invoice_from_native_text")

    test_parse_invoice_from_ocr_text()
    print("test_parse_invoice_from_ocr_text")

    test_parse_invoice_empty_text()
    print("test_parse_invoice_empty_text")

    test_parse_invoice_returns_invoice_type()
    print("test_parse_invoice_returns_invoice_type")

    print("\nВсе 4 теста пройдены!")