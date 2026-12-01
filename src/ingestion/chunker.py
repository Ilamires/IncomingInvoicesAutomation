from .chunk import Chunk

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.ocr.extracted_page import ExtractedPage


def chunk_pages(
    pages: list[ExtractedPage],
    source: str,
    inn: str,
    contract_number: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
) -> list[Chunk]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    chunks: list[Chunk] = []
    for page in pages:
        if not page.text.strip():
            continue
        pieces = splitter.split_text(page.text)
        for idx, piece in enumerate(pieces):
            chunks.append(
                Chunk(
                    chunk_id=f"{contract_number}_p{page.page_number}_{idx}",
                    text=piece,
                    source=source,
                    page=page.page_number,
                    inn=inn,
                    contract_number=contract_number,
                )
            )
    return chunks