import os

import asyncpg
import httpx
from loguru import logger

from api.database import Database


class ComponentChecker:
    def _normalize_ollama_model_name(self, name: str) -> str:
        return name if ":" in name else f"{name}:latest"


    async def _check_postgres(self, database: Database) -> bool:
        try:
            available = await database.check_connection()
        except (
            asyncpg.PostgresError,
            asyncpg.InterfaceError,
            OSError,
            TimeoutError,
        ) as error:
            logger.warning("PostgreSQL health check failed: {}", error)
            return False

        if not available:
            logger.warning("PostgreSQL is available but the pgvector extension is missing")
        return available


    async def _check_ollama(self) -> bool:
        ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        required_models = {
            self._normalize_ollama_model_name(os.getenv("LLM_MODEL", "qwen3.5:9b")),
            self._normalize_ollama_model_name(os.getenv("EMBEDDING_MODEL", "bge-m3")),
        }

        try:
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(connect=1.0, read=2.0, write=1.0, pool=1.0)
            ) as client:
                response = await client.get(f"{ollama_host}/api/tags")
                response.raise_for_status()
                payload = response.json()
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("Ollama health check failed: {}", error)
            return False

        models = payload.get("models") if isinstance(payload, dict) else None
        if not isinstance(models, list):
            logger.warning("Ollama returned an unexpected response from /api/tags")
            return False

        available_models = {
            self._normalize_ollama_model_name(model["name"])
            for model in models
            if isinstance(model, dict) and isinstance(model.get("name"), str)
        }
        missing_models = required_models - available_models
        if missing_models:
            logger.warning("Ollama models are missing: {}", ", ".join(sorted(missing_models)))
            return False
        return True