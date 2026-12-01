import httpx
from typing import List


OLLAMA_HOST = "http://localhost:11434"
EMBED_MODEL = "bge-m3"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)


def embed_texts(texts: List[str], batch_size: int = 16) -> List[List[float]]:
    if not texts:
        return []

    all_embeddings: List[List[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]

        response = httpx.post(
            f"{OLLAMA_HOST}/api/embed",
            json={"model": EMBED_MODEL, "input": batch},
            timeout=TIMEOUTS,
        )
        response.raise_for_status()

        embeddings = response.json()["embeddings"]

        if len(embeddings) != len(batch):
            raise ValueError(
                f"Ollama вернул {len(embeddings)} векторов вместо {len(batch)}"
            )

        for emb in embeddings:
            if len(emb) != 1024:
                raise ValueError(
                    f"Ожидалась размерность 1024, получена {len(emb)}"
                )

        all_embeddings.extend(embeddings)

    return all_embeddings