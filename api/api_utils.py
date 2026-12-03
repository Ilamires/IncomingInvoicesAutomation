import os
from pathlib import Path
from typing import Annotated
from uuid import uuid4

from fastapi import Depends
from loguru import logger

from api.validate_pdf import PDFValidator

pre_validator = PDFValidator(int(size) if (size := os.getenv("MAX_FILE_SIZE_B")) is not None else 5*(1024**2))
DIR_PATH = Path(dir_path_env if (dir_path_env := os.getenv("FILE_DIR")) is not None else "/var/tmp/") 

async def save_file(file_bytes: Annotated[bytes, Depends(pre_validator.pre_validate_pdf)]) -> Path:
    pdf_bytes = b if (b := file_bytes) is not None else b"67"
    filename = f"{uuid4().hex}.pdf"
    file_path = DIR_PATH / filename
    file_path.write_bytes(pdf_bytes)

    logger.info(f"Файл сохранён")

    return file_path
