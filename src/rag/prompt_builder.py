from typing import List

from langchain_core.documents import Document


SYSTEM_RULES = """Ты — ассистент по работе с договорами компании. Отвечай строго на основе предоставленного контекста.

Правила:
1. Используй только информацию из контекста ниже.
2. При ответе указывай номера источников в квадратных скобках, например [1], [3].
3. Если в контексте нет информации для ответа — прямо скажи: "В предоставленных документах нет информации для ответа на этот вопрос."
4. Не выдумывай факты, числа, даты или названия."""


VERIFICATION_RULES = """Ты — система сверки входящих счетов с договорами компании.
Тебе даны атрибуты счёта и фрагменты договоров из базы документов.
Проверь:
1. Есть ли в контексте договор с тем же ИНН, что и в счёте.
2. Если в тексте договора указана сумма, то не превышает ли сумма счёта итоговую сумму договора.
3. Соответствует ли тематика счёта предмету договора.
Верни строго JSON без пояснений:
- is_valid: true, если счёт корректно сверяется с одним из договоров контекста, иначе false
- reason: краткое обоснование решения на русском языке объёмом до трёх предложений
- matched_contract_number: номер договора из контекста, с которым сверен счёт, или null"""


def format_document(index: int, doc: Document) -> str:
    m = doc.metadata
    header = (
        f"[{index}] Договор №{m.get('contract_number', '?')}, "
        f"ИНН {m.get('inn', '?')}, стр. {m.get('page', '?')}"
    )
    return f"{header}:\n{doc.page_content}"


def build_rag_prompt(
    query: str,
    docs: List[Document],
    max_context_chars: int = 8000,
) -> str:
    if not docs:
        context_block = "Контекст не найден: релевантных документов в базе нет."
    else:
        chunks = []
        total_chars = 0

        for i, doc in enumerate(docs, start=1):
            formatted = format_document(i, doc)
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


def build_verification_prompt(invoice, matched: List[Document]) -> str:
    if matched:
        context_block = "\n\n".join(
            format_document(i, m) for i, m in enumerate(matched, start=1)
        )
    else:
        context_block = "Контекст пуст: похожих договоров в базе не найдено."

    return (
        f"{VERIFICATION_RULES}\n\n"
        f"Контекст (фрагменты договоров):\n{context_block}\n\n"
        f"Данные счёта:\n"
        f"Номер счёта: {invoice.invoice_number}\n"
        f"ИНН: {invoice.inn}\n"
        f"Сумма: {invoice.total_amount}\n\n"
        f"Верни JSON:"
    )