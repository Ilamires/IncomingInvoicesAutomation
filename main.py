import httpx

OLLAMA_HOST = "http://localhost:11434"
TIMEOUTS = httpx.Timeout(connect=10.0, read=300.0, write=10.0, pool=10.0)

r = httpx.post(
    f"{OLLAMA_HOST}/api/generate",
    json={
        "model": "qwen3.5:9b",
        "prompt": "Реши уравнение: 3x + 7 = 22. Ответь одной строкой.",
        "stream": False,
    },
    timeout=TIMEOUTS,
)
print("LLM ответ:", r.json()["response"].strip())

r = httpx.post(
    f"{OLLAMA_HOST}/api/embed",
    json={"model": "bge-m3", "input": ["тестовое предложение для эмбеддинга"]},
    timeout=TIMEOUTS,
)
vec = r.json()["embeddings"][0]
print(f"Размерность: {len(vec)}")
print(f"Первые 3 значения: {vec[:3]}")
print("\nOK: обе модели работают" if len(vec) == 1024
      else f"\nВНИМАНИЕ: ожидалась размерность 1024, получена {len(vec)}")