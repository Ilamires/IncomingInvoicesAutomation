from pathlib import Path

from models.api import IngestResponse
from models.domain import Invoice, Match, Report


class PDFProcessor:
    @staticmethod
    async def contract_process(contract_path: Path) -> IngestResponse:
        print(contract_path.name)

        return IngestResponse(contract_id=45, chunks_count=34)

    @staticmethod
    async def invoce_precess(invoice_path: Path) -> Report:
        print(invoice_path.name)
        invoice = Invoice(
            invoice_number="TEST-001",
            inn="0000000000",
            total_amount=56.34,
        )
        match = Match(
            contract_number="TEST-CONTRACT-001",
            inn="0000000000",
            counterparty_name="Тестовый контрагент",
            description="Тестовая поставка офисных принадлежностей",
            source="contracts/test_contract.pdf",
            page=1,
            score=0.92,
            dense_score=0.89,
            bm25_score=0.78,
        )

        return Report(
            invoice=invoice,
            matches=[match],
            top_k=3,
            latency_ms=1.0,
        )