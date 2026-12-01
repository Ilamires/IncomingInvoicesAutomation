from dataclasses import dataclass


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int
    text: str


def get_full_text(pages: list[ExtractedPage]) -> str:
    return "\n\n".join(p.text for p in pages if p.text)
