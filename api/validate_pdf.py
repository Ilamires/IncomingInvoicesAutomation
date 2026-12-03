from typing import Annotated

from fastapi import File, HTTPException, UploadFile, status
from loguru import logger


class PDFValidator:
    max_pdf_size_bytes: int

    def __init__(self, max_pdf_size_bytes: int) -> None:
        self.max_pdf_size_bytes = max_pdf_size_bytes
    
    async def pre_validate_pdf(
            self, 
            file: Annotated[UploadFile, File(description="PDF-документ")]
            ) -> bytes:
        if file.content_type != "application/pdf":
            logger.warning(f"Файл {file.filename} не pdf")

            raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Файл пустой или превышает допустимый размер.",
                )

        content = await file.read()

        if not content or len(content) > self.max_pdf_size_bytes:
            logger.warning(f"Размер файла {file.filename} больше {self.max_pdf_size_bytes} байт")

            raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="Файл пустой или превышает допустимый размер.",
                )

        if not content[:1024].lstrip().startswith(b"%PDF-"):
            logger.warning(f"Файл {file.filename} не корректный pdf")

            raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Файл не является корректным PDF (неверная сигнатура).",
                )

        return content