from pathlib import Path

from models.api import IngestResponse
from models.domain import Report


class PDFProcessor:
    @staticmethod
    async def contract_process(contract_path: Path) -> IngestResponse:
        ...

    @staticmethod
    async def invoce_precess(invoice_path: Path) -> Report:
        ...