import os
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, HTTPException, status

from api.validate_pdf import PDFValidator, ValidateResult

pre_validator = PDFValidator()
DIR_PATH = Path(dir_path_env if (dir_path_env := os.getenv("FILE_DIR")) is not None else "/var/tmp/") 

async def save_file(file_validated: Annotated[ValidateResult, Depends(pre_validator.pre_validate_pdf)]) -> Path:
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

    return file_path
