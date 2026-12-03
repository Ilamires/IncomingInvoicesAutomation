from __future__ import annotations

import os
import sys
from asyncio import gather
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import (
    Depends,
    FastAPI,
    Form,
    Response,
    status,
)
from loguru import logger

from adapters.pdfprocesser import PDFProcessor
from api.api_utils import save_file
from api.componentChecker import ComponentChecker
from api.database import Database, DatabaseSettings
from src.models.api import HealthResponse, IngestResponse
from src.models.domain import Report

logger.remove()
logger.add(
    sys.stderr,
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {name}:{function}:{line} | {message}",
)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    database = await Database.connect(DatabaseSettings.from_env())
    application.state.database = database
    
    try:
        yield
    finally:
        await database.close()


app = FastAPI(
    title="RAG Agent — сверка чеков с договорами",
    version="0.2.0",
    lifespan=lifespan,
)

@app.get(
    "/health",
    response_model=HealthResponse,
    responses={
        503: {
            "model": HealthResponse,
            "description": "Сервис не готов: недоступна PostgreSQL или Ollama",
        }
    },
)
async def health(
    response: Response, 
    component_checker: Annotated[ComponentChecker, Depends(ComponentChecker)]
    ) -> HealthResponse:
    database: Database = app.state.database

    postgres, ollama = await gather(
        component_checker._check_postgres(database),
        component_checker._check_ollama(),
    )

    ready = postgres and ollama
    response.status_code = 200 if ready else 503

    return HealthResponse(
        status="ok" if ready else "degraded",
        postgres=postgres,
        ollama=ollama,
    )


@app.post("/ingest", response_model=IngestResponse)
async def ingest(
    file_path: Annotated[Path, Depends(save_file)]
    ):
    process_result = await PDFProcessor.contract_process(file_path)
    file_path.unlink(missing_ok=True)

    logger.info(f"Удалили входной файл {file_path.name} c из файловой системы")

    return {"status_code": status.HTTP_200_OK, "result": process_result}


@app.post("/ask", response_model=Report)
async def ask(
    file_path: Annotated[Path, Depends(save_file)],
    top_k: int = Form(default=3),
):
    process_result = await PDFProcessor.invoce_precess(file_path)
    file_path.unlink(missing_ok=True)

    logger.info(f"Удалили входной файл {file_path.name} c из файловой системы")

    return {"status_code": status.HTTP_200_OK, "result": process_result}


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.api:app",
        host="127.0.0.1",
        port=8000,
        env_file=".env",
    )

