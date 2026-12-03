import pytest

from src.rag.prompt_builder import build_rag_prompt, format_chunk, SYSTEM_RULES
from src.rag.searcher import SearchResult


def _make_result(chunk_id: str, text: str, page: int = 1) -> SearchResult:
    return SearchResult(
        chunk_id=chunk_id,
        text=text,
        source="doc.pdf",
        page=page,
        inn="7700000001",
        contract_number="100/2026",
        score=0.03,
    )


def test_prompt_contains_query():
    results = [_make_result("c1", "текст чанка")]
    prompt = build_rag_prompt("Какие условия оплаты?", results)
    assert "Какие условия оплаты?" in prompt


def test_prompt_contains_system_rules():
    results = [_make_result("c1", "текст чанка")]
    prompt = build_rag_prompt("вопрос", results)
    assert "ассистент по работе с договорами" in prompt
    assert "Не выдумывай факты" in prompt


def test_prompt_contains_all_chunks_numbered():
    results = [
        _make_result("c1", "первый чанк"),
        _make_result("c2", "второй чанк"),
        _make_result("c3", "третий чанк"),
    ]
    prompt = build_rag_prompt("вопрос", results)
    assert "[1]" in prompt
    assert "[2]" in prompt
    assert "[3]" in prompt
    assert "первый чанк" in prompt
    assert "второй чанк" in prompt
    assert "третий чанк" in prompt


def test_prompt_contains_metadata():
    results = [_make_result("c1", "текст", page=3)]
    prompt = build_rag_prompt("вопрос", results)
    assert "Договор №100/2026" in prompt
    assert "ИНН 7700000001" in prompt
    assert "стр. 3" in prompt


def test_prompt_empty_results():
    prompt = build_rag_prompt("вопрос без контекста", [])
    assert "Контекст не найден" in prompt
    assert "вопрос без контекста" in prompt


def test_prompt_context_truncation():
    long_text = "х" * 3000
    results = [
        _make_result("c1", long_text + " ПЕРВЫЙ"),
        _make_result("c2", long_text + " ВТОРОЙ"),
        _make_result("c3", long_text + " ТРЕТИЙ"),
    ]
    prompt = build_rag_prompt("вопрос", results, max_context_chars=7000)
    assert "ПЕРВЫЙ" in prompt
    assert "ВТОРОЙ" in prompt
    assert "ТРЕТИЙ" not in prompt


def test_format_chunk_structure():
    result = _make_result("c1", "текст чанка", page=2)
    formatted = format_chunk(5, result)
    assert formatted.startswith("[5] Договор №100/2026")
    assert "стр. 2" in formatted
    assert formatted.endswith("текст чанка")


if __name__ == "__main__":
    test_prompt_contains_query()
    print("test_prompt_contains_query")

    test_prompt_contains_system_rules()
    print("test_prompt_contains_system_rules")

    test_prompt_contains_all_chunks_numbered()
    print("test_prompt_contains_all_chunks_numbered")

    test_prompt_contains_metadata()
    print("test_prompt_contains_metadata")

    test_prompt_empty_results()
    print("test_prompt_empty_results")

    test_prompt_context_truncation()
    print("test_prompt_context_truncation")

    test_format_chunk_structure()
    print("test_format_chunk_structure")

    print("\nВсе 7 тестов пройдены!")