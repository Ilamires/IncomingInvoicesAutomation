import httpx
from typing import List


def embed_texts(
    embed_host: str,
    embed_model: str,
    texts: List[str],
    timeouts: httpx.Timeout,
    batch_size: int = 16,
) -> List[List[float]]:
    if not texts:
        return []

    all_embeddings: List[List[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]

        response = httpx.post(
            f"{embed_host}/api/embed",
            json={"model": embed_model, "input": batch},
            timeout=timeouts,
        )
        response.raise_for_status()

        embeddings = response.json()["embeddings"]

        if len(embeddings) != len(batch):
            raise ValueError(
                f"{embed_model} вернул {len(embeddings)} векторов вместо {len(batch)}"
            )

        for emb in embeddings:
            if len(emb) != 1024:
                raise ValueError(
                    f"Ожидалась размерность 1024, получена {len(emb)}"
                )

        all_embeddings.extend(embeddings)

    return all_embeddings