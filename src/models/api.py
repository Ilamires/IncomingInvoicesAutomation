from __future__ import annotations

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    code: int
    message: str

class IngestResponse(BaseModel):
    contract_id: int
    chunks_count: int


class HealthResponse(BaseModel):
    status: str
    ollama: bool
    postgres: bool
