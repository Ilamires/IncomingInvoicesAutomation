import httpx
from unittest.mock import MagicMock

from src.models.domain import Invoice
from src.matching.matcher import verify_invoice, group_by_contract
from src.rag.searcher import SearchResult

TEST_TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)


def _make_invoice(**kwargs):
    data = {"invoice_number": "123", "inn": "7700000001", "total_amount": 1000.0}
    data.update(kwargs)
    return Invoice(**data)


def _make_chunk(chunk_id, contract_number, score):
    return SearchResult(
        chunk_id=chunk_id,
        text="текст договора",
        source="doc.pdf",
        page=1,
        inn="7700000001",
        contract_number=contract_number,
        score=score,
    )


def _mock_llm(monkeypatch, decision):
    def fake_post(url, json, timeout, **kwargs):
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                import json as _json
                return {"response": _json.dumps(decision)}
        return R()

    monkeypatch.setattr("src.matching.matcher.httpx.post", fake_post)


def test_verify_accepted_by_model(monkeypatch):
    chunks = [_make_chunk("c1", "100/2026", 0.03), _make_chunk("c2", "105/2026", 0.02)]

    def fake_search(host, model, conn, query, timeouts, top_k, filter_inn=None):
        return chunks

    monkeypatch.setattr("src.matching.matcher.hybrid_search", fake_search)
    _mock_llm(monkeypatch, {
        "is_valid": True,
        "reason": "ИНН и сумма совпадают с договором 100/2026",
        "matched_contract_number": "100/2026",
    })

    report = verify_invoice("h", "m", "h", "m", MagicMock(), _make_invoice(), TEST_TIMEOUTS)

    assert "ВЕРДИКТ: ACCEPTED" in report
    assert "Сверен с договором: 100/2026" in report
    assert "Договор №100/2026" in report


def test_verify_rejected_by_model(monkeypatch):
    def fake_search(host, model, conn, query, timeouts, top_k, filter_inn=None):
        return [_make_chunk("c1", "200/2026", 0.03)]

    monkeypatch.setattr("src.matching.matcher.hybrid_search", fake_search)
    _mock_llm(monkeypatch, {
        "is_valid": False,
        "reason": "В контексте нет договора с ИНН 7700000001",
        "matched_contract_number": None,
    })

    report = verify_invoice("h", "m", "h", "m", MagicMock(), _make_invoice(), TEST_TIMEOUTS)

    assert "ВЕРДИКТ: REJECTED" in report
    assert "нет договора с ИНН" in report
    assert "Сверен с договором: не найден" in report


def test_verify_missing_attributes_no_llm_call(monkeypatch):
    calls = []

    def fake_search(*args, **kwargs):
        calls.append(1)
        return []

    monkeypatch.setattr("src.matching.matcher.hybrid_search", fake_search)
    _mock_llm(monkeypatch, {"is_valid": True, "reason": "x", "matched_contract_number": None})

    report = verify_invoice(
        "h", "m", "h", "m", MagicMock(),
        _make_invoice(inn=""), TEST_TIMEOUTS,
    )

    assert "ВЕРДИКТ: REJECTED" in report
    assert "не удалось извлечь атрибуты" in report
    assert calls == []


def test_group_by_contract_keeps_best():
    chunks = [
        _make_chunk("c1", "A", 0.01),
        _make_chunk("c2", "A", 0.05),
        _make_chunk("c3", "B", 0.03),
    ]
    grouped = group_by_contract(chunks)
    assert len(grouped) == 2
    assert grouped[0].contract_number == "A"
    assert grouped[0].score == 0.05


if __name__ == "__main__":
    test_verify_accepted_by_model(None)
    print("test_verify_accepted_by_model")

    test_verify_rejected_by_model(None)
    print("test_verify_rejected_by_model")

    test_verify_missing_attributes_no_llm_call(None)
    print("test_verify_missing_attributes_no_llm_call")

    test_group_by_contract_keeps_best()
    print("test_group_by_contract_keeps_best")

    print("\nВсе 4 теста пройдены!")