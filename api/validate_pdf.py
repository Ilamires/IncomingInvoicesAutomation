from dataclasses import dataclass
from typing import Annotated

from fastapi import File, UploadFile, status


@dataclass
class ValidateResult:
    status_code: int = -1
    file_bytes: bytes | None = None

class PDFValidator:
    max_pdf_size_bytes: int

    def __init__(self, max_pdf_size_bytes: int = 5*(1024**2)) -> None:
        self.max_pdf_size_bytes = max_pdf_size_bytes
    
    async def pre_validate_pdf(
            self, 
            file: Annotated[UploadFile, File(description="PDF-документ")]
            ) -> ValidateResult:
        if file.content_type != "application/pdf":
            return ValidateResult(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

        content = await file.read()

        if not content or len(content) > self.max_pdf_size_bytes:
            return ValidateResult(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

        if not content[:1024].lstrip().startswith(b"%PDF-"):
            return ValidateResult(status.HTTP_400_BAD_REQUEST)

        return ValidateResult(-1, content)