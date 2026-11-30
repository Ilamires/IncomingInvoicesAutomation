from __future__ import annotations

from pydantic import BaseModel


class IngestResponse(BaseModel):
    contract_id: int
    chunks_count: int


class HealthResponse(BaseModel):
    status: str
    ollama: bool
    postgres: bool
