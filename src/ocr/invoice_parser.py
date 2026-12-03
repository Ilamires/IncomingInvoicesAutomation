import json

import httpx
from pydantic import ValidationError

from src.models.domain import Invoice


INVOICE_SCHEMA = {
    "type": "object",
    "properties": {
        "invoice_number": {"type": "string"},
        "inn": {"type": "string"},
        "total_amount": {"type": "number"},
    },
    "required": ["invoice_number", "inn", "total_amount"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """Ты — система извлечения данных из счетов.
Извлеки из текста счёта 3 поля и верни строго JSON без пояснений:
- invoice_number: номер счёта (строка)
- inn: ИНН контрагента (строка, 10 или 12 цифр)
- total_amount: сумма счёта (число, только цифры, без "рублей" и пробелов)

Если поле не найдено — верни null для этого поля.
Формат ответа: {"invoice_number": "...", "inn": "...", "total_amount": ...}"""

RETRY_PROMPT = """Ты допустил ошибку в формате JSON.
Верни строго JSON без пояснений:
{{"invoice_number": "...", "inn": "...", "total_amount": ...}}

Текст счёта:
{text}"""


def parse_invoice(
    llm_host: str,
    llm_model: str,
    text: str,
    timeouts: httpx.Timeout,
    max_retries: int = 2,
) -> Invoice:
    if not text.strip():
        raise ValueError("Текст чека пуст")

    prompt = f"{SYSTEM_PROMPT}\n\nТекст счёта:\n{text}"

    for attempt in range(max_retries + 1):
        try:
            response = httpx.post(
                f"{llm_host}/api/generate",
                json={
                    "model": llm_model,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "format": INVOICE_SCHEMA,
                },
                timeout=timeouts,
            )
            response.raise_for_status()

            llm_response = response.json()["response"].strip()

            start = llm_response.find("{")
            end = llm_response.rfind("}") + 1
            if start == -1 or end == 0:
                raise ValueError(f"LLM не вернул JSON: {llm_response}")

            json_str = llm_response[start:end]
            data = json.loads(json_str)

            invoice = Invoice.model_validate(data)
            return invoice

        except (json.JSONDecodeError, ValidationError, KeyError, ValueError) as e:
            if attempt == max_retries:
                raise ValueError(f"Не удалось извлечь атрибуты после {max_retries + 1} попыток: {e}")

            print(f"Попытка {attempt + 1} не удалась, retry...")
            prompt = RETRY_PROMPT.format(text=text)

    raise ValueError("Неожиданная ошибка")