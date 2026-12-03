from typing import List

from src.rag.searcher import SearchResult


SYSTEM_RULES = """Ты — ассистент по работе с договорами компании. Отвечай строго на основе предоставленного контекста.

Правила:
1. Используй только информацию из контекста ниже.
2. При ответе указывай номера источников в квадратных скобках, например [1], [3].
3. Если в контексте нет информации для ответа — прямо скажи: "В предоставленных документах нет информации для ответа на этот вопрос."
4. Не выдумывай факты, числа, даты или названия."""


def format_chunk(index: int, result: SearchResult) -> str:
    header = (
        f"[{index}] Договор №{result.contract_number}, "
        f"ИНН {result.inn}, стр. {result.page}"
    )
    return f"{header}:\n{result.text}"


def build_rag_prompt(
    query: str,
    search_results: List[SearchResult],
    max_context_chars: int = 8000,
) -> str:
    if not search_results:
        context_block = "Контекст не найден: релевантных документов в базе нет."
    else:
        chunks = []
        total_chars = 0

        for i, result in enumerate(search_results, start=1):
            formatted = format_chunk(i, result)
            if total_chars + len(formatted) > max_context_chars:
                break
            chunks.append(formatted)
            total_chars += len(formatted)

        context_block = "\n\n".join(chunks)

    return (
        f"{SYSTEM_RULES}\n\n"
        f"Контекст:\n{context_block}\n\n"
        f"Вопрос: {query}\n\n"
        f"Ответ:"
    )