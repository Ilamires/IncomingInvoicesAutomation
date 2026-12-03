from pathlib import Path

from models.api import IngestResponse


class PDFProcessor:
    @staticmethod
    async def contract_process(contract_path: Path) -> IngestResponse:
        ...