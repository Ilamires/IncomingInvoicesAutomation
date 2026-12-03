import httpx
import pytest

from src.ingestion.embedder import embed_texts


TEST_HOST = "http://localhost:11434"
TEST_MODEL = "bge-m3"
TEST_TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)


def _mock_response(batch):
    import random
    random.seed(42)
    return {
        "embeddings": [[random.random() for _ in range(1024)] for _ in batch],
        "model": TEST_MODEL,
    }


def test_embed_empty_list():
    assert embed_texts(TEST_HOST, TEST_MODEL, [], TEST_TIMEOUTS) == []


def test_embed_single_text(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout, **kwargs):
        captured["url"] = url
        captured["json"] = json
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                return _mock_response(json["input"])
        return R()

    monkeypatch.setattr("src.ingestion.embedder.httpx.post", fake_post)

    vecs = embed_texts(TEST_HOST, TEST_MODEL, ["тестовое предложение"], TEST_TIMEOUTS)

    assert len(vecs) == 1
    assert len(vecs[0]) == 1024
    assert captured["url"] == f"{TEST_HOST}/api/embed"
    assert captured["json"]["model"] == TEST_MODEL


def test_embed_batch(monkeypatch):
    def fake_post(url, json, timeout, **kwargs):
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                return _mock_response(json["input"])
        return R()

    monkeypatch.setattr("src.ingestion.embedder.httpx.post", fake_post)

    texts = [f"текст номер {i}" for i in range(50)]
    vecs = embed_texts(TEST_HOST, TEST_MODEL, texts, TEST_TIMEOUTS, batch_size=16)

    assert len(vecs) == 50
    for v in vecs:
        assert len(v) == 1024


def test_embed_preserves_order(monkeypatch):
    call_count = 0

    def fake_post(url, json, timeout, **kwargs):
        nonlocal call_count
        call_count += 1
        class R:
            def raise_for_status(self):
                pass
            def json(self):
                batch = json["input"]
                return {
                    "embeddings": [[float(call_count)] * 1024 for _ in batch],
                    "model": TEST_MODEL,
                }
        return R()

    monkeypatch.setattr("src.ingestion.embedder.httpx.post", fake_post)

    texts = ["a", "b", "c", "d", "e"]
    vecs = embed_texts(TEST_HOST, TEST_MODEL, texts, TEST_TIMEOUTS, batch_size=2)

    assert len(vecs) == 5
    assert vecs[0][0] == 1.0
    assert vecs[2][0] == 2.0
    assert vecs[4][0] == 3.0


if __name__ == "__main__":
    test_embed_empty_list()
    print("test_embed_empty_list")

    test_embed_single_text(None)
    print("test_embed_single_text")

    test_embed_batch(None)
    print("test_embed_batch")

    test_embed_preserves_order(None)
    print("test_embed_preserves_order")

    print("\nВсе 4 теста пройдены!")