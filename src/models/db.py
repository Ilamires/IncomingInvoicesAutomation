from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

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
    inn: Optional[str] = None
    contract_number: Optional[str] = None
    embedding: Optional[list[float]] = None


class InvoiceRecord(BaseModel):
    id: int
    invoice_number: str
    inn: str
    total_amount: float
    source_path: str
    created_at: datetime


class QueryLogRecord(BaseModel):
    id: int
    invoice_number: Optional[str] = None
    top_k: Optional[int] = None
    latency_ms: Optional[float] = None
    response_json: Optional[dict[str, Any]] = None
    created_at: datetime
