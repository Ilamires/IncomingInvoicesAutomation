import json
from typing import List

import httpx
import psycopg
from langchain_core.documents import Document

from src.models.domain import Invoice
from src.ocr.PDF_detector import detect_pdf_type
from src.ocr.native_extractor import extract_text_native
from src.ocr.scan_extractor import extract_text_scan
from src.ocr.extracted_page import get_full_text
from src.ocr.invoice_parser import parse_invoice
from src.rag.prompt_builder import build_verification_prompt
from src.rag.retriever import (
    get_embeddings,
    build_hybrid_retriever,
    group_by_contract_docs,
)


VERIFICATION_SCHEMA = {
    "type": "object",
    "properties": {
        "is_valid": {"type": "boolean"},
        "reason": {"type": "string"},
        "matched_contract_number": {"type": ["string", "null"]},
    },
    "required": ["is_valid", "reason", "matched_contract_number"],
    "additionalProperties": False,
}


def _call_verification_llm(
    llm_host: str,
    llm_model: str,
    prompt: str,
    timeouts: httpx.Timeout,
    max_retries: int = 2,
) -> dict:
    for attempt in range(max_retries + 1):
        try:
            response = httpx.post(
                f"{llm_host}/api/generate",
                json={
                    "model": llm_model,
                    "prompt": prompt,
                    "stream": False,
                    "think": False,
                    "format": VERIFICATION_SCHEMA,
                },
                timeout=timeouts,
            )
            response.raise_for_status()

            raw = response.json()["response"].strip()
            start = raw.find("{")
            end = raw.rfind("}") + 1
            if start == -1 or end == 0:
                raise ValueError(f"LLM не вернул JSON: {raw}")

            return json.loads(raw[start:end])

        except (json.JSONDecodeError, ValueError, KeyError) as e:
            if attempt == max_retries:
                raise ValueError(
                    f"Не удалось получить вердикт после {max_retries + 1} попыток: {e}"
                )

    raise ValueError("Неожиданная ошибка")


def _format_docs_block(matched: List[Document]) -> List[str]:
    lines = ["Похожие договоры (контекст):"]
    if not matched:
        lines.append("  (нет)")
    for i, doc in enumerate(matched, start=1):
        m = doc.metadata
        lines.append(f"  {i}. Договор №{m['contract_number']}, стр. {m['page']}")
        lines.append(f"     Цитата: {doc.page_content[:150]}...")
    return lines


def verify_invoice(
    llm_host: str,
    llm_model: str,
    embed_host: str,
    embed_model: str,
    conn_string: str,
    db_url: str,
    invoice: Invoice,
    timeouts: httpx.Timeout,
    top_k: int = 5,
) -> str:
    if not invoice.invoice_number or not invoice.inn or invoice.total_amount is None:
        return (
            "ВЕРДИКТ: REJECTED\n"
            f"Номер счёта: {invoice.invoice_number}\n"
            f"ИНН: {invoice.inn}\n"
            f"Сумма: {invoice.total_amount}\n"
            "Причина: не удалось извлечь атрибуты счёта, сверка невозможна"
        )

    embeddings = get_embeddings(embed_host, embed_model)
    retriever = build_hybrid_retriever(conn_string, db_url, embeddings, top_k=top_k)

    query = f"Договор с ИНН {invoice.inn} на сумму {invoice.total_amount} рублей"
    docs = retriever.invoke(query)#[:top_k]
    matched = group_by_contract_docs(docs)

    prompt = build_verification_prompt(invoice, matched)
    decision = _call_verification_llm(llm_host, llm_model, prompt, timeouts)

    verdict = "ACCEPTED" if decision.get("is_valid") else "REJECTED"

    lines = [f"ВЕРДИКТ: {verdict}", f"Номер счёта: {invoice.invoice_number}", f"ИНН: {invoice.inn}",
             f"Сумма: {invoice.total_amount}", f"Обоснование модели: {decision.get('reason', '')}",
             f"Сверен с договором: {decision.get('matched_contract_number') or 'не найден'}"]
    lines += _format_docs_block(matched)

    return "\n".join(lines)


def verify_invoice_path(
    llm_host: str,
    llm_model: str,
    embed_host: str,
    embed_model: str,
    conn_string: str,
    db_url: str,
    invoice_path: str,
    timeouts: httpx.Timeout,
    top_k: int = 5,
) -> str:
    pdf_type = detect_pdf_type(invoice_path)

    if pdf_type == "native":
        pages = extract_text_native(invoice_path)
    else:
        pages = extract_text_scan(invoice_path)

    text = get_full_text(pages)
    invoice = parse_invoice(llm_host, llm_model, text, timeouts)

    return verify_invoice(
        llm_host, llm_model, embed_host, embed_model, conn_string, db_url,
        invoice, timeouts, top_k=top_k,
    )