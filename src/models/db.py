from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class Contract(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    contract_number: str
    inn: str
    counterparty_name: str
    description: str
    source_path: str
    created_at: datetime


class ContractCreate(BaseModel):
    contract_number: str
    inn: str
    counterparty_name: str
    description: str
    source_path: str


class Chunk(BaseModel):
    chunk_id: str
    contract_id: int
    text: str
    source: str
    page: int
    inn: str | None = None
    contract_number: str | None = None
    embedding: list[float] | None = None


class InvoiceRecord(BaseModel):
    id: int
    invoice_number: str
    inn: str
    total_amount: float
    source_path: str
    created_at: datetime


class QueryLogRecord(BaseModel):
    id: int
    invoice_number: str | None = None
    top_k: int | None = None
    latency_ms: float | None = None
    response_json: dict[str, Any] | None = None
    created_at: datetime
