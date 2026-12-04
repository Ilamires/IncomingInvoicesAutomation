import httpx
import pytest

from src.ocr.invoice_parser import parse_invoice


TEST_HOST = "http://localhost:11434"
TEST_MODEL = "qwen3.5:9b"
TEST_TIMEOUTS = httpx.Timeout(connect=10.0, read=120.0, write=10.0, pool=10.0)


def test_parse_invoice_returns_invoice(monkeypatch):
    def fake_post(url, json, timeout, **kwargs):
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                return {
                    "response": '{"invoice_number": "123/2026", "inn": "7700000001", "total_amount": 5000.50}'
                }
        return R()

    monkeypatch.setattr("src.ocr.invoice_parser.httpx.post", fake_post)

    invoice = parse_invoice(TEST_HOST, TEST_MODEL, "текст счёта", TEST_TIMEOUTS)

    assert invoice.invoice_number == "123/2026"
    assert invoice.inn == "7700000001"
    assert invoice.total_amount == 5000.50


def test_parse_invoice_empty_text_raises():
    with pytest.raises(ValueError, match="Текст чека пуст"):
        parse_invoice(TEST_HOST, TEST_MODEL, "", TEST_TIMEOUTS)


def test_parse_invoice_invalid_json_retries(monkeypatch):
    call_count = 0

    def fake_post(url, json, timeout, **kwargs):
        nonlocal call_count
        call_count += 1
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                if call_count == 1:
                    return {"response": "не JSON"}
                return {
                    "response": '{"invoice_number": "456", "inn": "7700000002", "total_amount": 1000}'
                }
        return R()

    monkeypatch.setattr("src.ocr.invoice_parser.httpx.post", fake_post)

    invoice = parse_invoice(TEST_HOST, TEST_MODEL, "текст", TEST_TIMEOUTS, max_retries=2)

    assert invoice.invoice_number == "456"
    assert call_count == 2


def test_parse_invoice_passes_config(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout, **kwargs):
        captured["url"] = url
        captured["json"] = json
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                return {
                    "response": '{"invoice_number": "789", "inn": "7700000003", "total_amount": 2000}'
                }
        return R()

    monkeypatch.setattr("src.ocr.invoice_parser.httpx.post", fake_post)

    parse_invoice(TEST_HOST, TEST_MODEL, "текст", TEST_TIMEOUTS)

    assert captured["url"] == f"{TEST_HOST}/api/generate"
    assert captured["json"]["model"] == TEST_MODEL
    assert captured["json"]["stream"] is False


if __name__ == "__main__":
    test_parse_invoice_returns_invoice(None)
    print("test_parse_invoice_returns_invoice")

    test_parse_invoice_empty_text_raises()
    print("test_parse_invoice_empty_text_raises")

    test_parse_invoice_invalid_json_retries(None)
    print("test_parse_invoice_invalid_json_retries")

    test_parse_invoice_passes_config(None)
    print("test_parse_invoice_passes_config")

    print("\nВсе 4 теста пройдены!")