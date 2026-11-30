from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class Invoice(BaseModel):
    invoice_number: str = Field(..., description="Номер счёта")
    inn: str = Field(..., description="ИНН контрагента")
    total_amount: float = Field(..., gt=0, description="Сумма счёта, руб.")

    def to_verbal(self) -> dict[str, str]:
        return {
            "invoice_number (номер счёта)": self.invoice_number,
            "inn (ИНН)": self.inn,
            "total_amount (сумма, руб.)": f"{self.total_amount:.2f}",
        }


class RetrievedChunk(BaseModel):
    chunk_id: str
    contract_id: int
    contract_number: Optional[str] = None
    inn: Optional[str] = None
    text: str
    source: str
    page: int
    cosine_similarity: float = Field(..., description="1 - (embedding <=> query)")
    bm25_score: float = Field(..., description="ts_rank лексической компоненты")
    score: float = Field(..., description="Итоговый score после RRF")


class Match(BaseModel):
    contract_number: str
    inn: str
    counterparty_name: str
    description: str
    source: str = Field(..., description="Цитирование: путь к PDF")
    page: int = Field(..., description="Цитирование: страница")
    score: float
    dense_score: float
    bm25_score: float


class Report(BaseModel):
    invoice: Invoice
    matches: list[Match]
    top_k: int = 3
    latency_ms: float
