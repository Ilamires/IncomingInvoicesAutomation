import pytest

from src.rag.searcher import _rrf_merge, SearchResult, RRF_K


def _make_row(chunk_id: str, rank: int) -> dict:
    return {
        "chunk_id": chunk_id,
        "text": f"текст {chunk_id}",
        "source": "doc.pdf",
        "page": 1,
        "inn": "7700000000",
        "contract_number": "45/2026",
        "score": 1.0 / rank,
    }


def test_rrf_merge_two_lists():
    dense = [_make_row("B", 1), _make_row("A", 2), _make_row("C", 3)]
    sparse = [_make_row("B", 1), _make_row("A", 3), _make_row("D", 4)]

    results = _rrf_merge(dense, sparse, top_k=3)

    assert len(results) == 3
    ids = [r.chunk_id for r in results]
    assert "A" in ids
    assert "B" in ids
    assert results[0].chunk_id == "B"
    assert results[1].chunk_id == "A"


def test_rrf_merge_empty_lists():
    results = _rrf_merge([], [], top_k=5)
    assert results == []


def test_rrf_merge_single_list():
    dense = [_make_row("X", 1), _make_row("Y", 2)]
    results = _rrf_merge(dense, [], top_k=5)
    assert len(results) == 2
    assert results[0].chunk_id == "X"
    assert results[1].chunk_id == "Y"


def test_rrf_merge_top_k_limit():
    dense = [_make_row(f"C{i}", i + 1) for i in range(10)]
    sparse = [_make_row(f"C{i}", 10 - i) for i in range(10)]
    results = _rrf_merge(dense, sparse, top_k=3)
    assert len(results) == 3


def test_rrf_deduplication():
    dense = [_make_row("A", 1)]
    sparse = [_make_row("A", 1)]
    results = _rrf_merge(dense, sparse, top_k=5)
    assert len(results) == 1
    expected = 1.0 / (RRF_K + 1) + 1.0 / (RRF_K + 1)
    assert abs(results[0].score - expected) < 1e-9


if __name__ == "__main__":
    test_rrf_merge_two_lists()
    print("test_rrf_merge_two_lists")

    test_rrf_merge_empty_lists()
    print("test_rrf_merge_empty_lists")

    test_rrf_merge_single_list()
    print("test_rrf_merge_single_list")

    test_rrf_merge_top_k_limit()
    print("test_rrf_merge_top_k_limit")

    test_rrf_deduplication()
    print("test_rrf_deduplication")

    print("\nВсе 5 тестов пройдены!")