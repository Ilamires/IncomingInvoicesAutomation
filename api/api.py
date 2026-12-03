from __future__ import annotations

import os
import sys
from asyncio import gather
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from loguru import logger

from adapters.pdfprocesser import PDFProcessor
from api.componentChecker import ComponentChecker
from api.database import Database, DatabaseSettings
from api.validate_pdf import PDFValidator, ValidateResult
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

DIR_PATH = Path(dir_path_env if (dir_path_env := os.getenv("FILE_DIR")) is not None else "/var/tmp/") 

pre_validator = PDFValidator()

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
    file_validated: Annotated[ValidateResult, Depends(pre_validator.pre_validate_pdf)]
    ):
    if file_validated.status_code != -1:
        match file_validated.status_code:
            case status.HTTP_415_UNSUPPORTED_MEDIA_TYPE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Файл пустой или превышает допустимый размер.",
                )
            case status.HTTP_400_BAD_REQUEST:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Файл не является корректным PDF (неверная сигнатура).",
                )
            case status.HTTP_413_REQUEST_ENTITY_TOO_LARGE:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Файл пустой или превышает допустимый размер.",
                )
            case _:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Ошибка валидации файла"
                )

    pdf_bytes = b if (b := file_validated.file_bytes) is not None else b"67"
    filename = f"{uuid4().hex}.pdf"
    file_path = DIR_PATH / filename
    file_path.write_bytes(pdf_bytes)

    process_result = await PDFProcessor.contract_process(file_path)
    file_path.unlink(missing_ok=True)

    return {"status_code": status.HTTP_200_OK, "result": process_result}


@app.post("/ask", response_model=Report)
async def ask(
    file: UploadFile = File(...),
    top_k: int = Form(default=3),
) -> Report:
    ...


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "api.api:app",
        host="127.0.0.1",
        port=8000,
        env_file=".env",
    )

