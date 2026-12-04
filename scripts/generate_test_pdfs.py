from fpdf import FPDF
from pathlib import Path
from PIL import Image, ImageFilter
import tempfile
import pymupdf

FONT_PATH = "../tests/fonts/dejavu_sans/DejaVuSans.ttf"

def create_native_pdf(path: str, text: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", FONT_PATH)
    pdf.set_font("DejaVu", size=12)
    pdf.multi_cell(0, 6, text)
    pdf.output(path)


def create_scan_pdf(path: str, text: str, dpi: int = 150) -> None:
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        temp_pdf = tmp.name

    create_native_pdf(temp_pdf, text)

    doc = pymupdf.open(temp_pdf)
    page = doc[0]

    zoom = dpi / 72
    mat = pymupdf.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    doc.close()

    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    img = img.filter(ImageFilter.GaussianBlur(radius=1))
    img.save(path, "PDF", save_all=True)

    Path(temp_pdf).unlink()


if __name__ == "__main__":
    path = "../tests/test_files"
    native_pdf_name = "native_contract.pdf"
    scan_pdf_name = "scan_invoice.pdf"
    Path(path).mkdir(exist_ok=True)

    create_native_pdf(
        f"{path}/{native_pdf_name}",
        "Договор №45/2026 от 01.12.2026\n"
        "Поставщик: ООО Ромашка, ИНН 7700000000\n"
        "Предмет: Поставка канцелярских товаров\n"
        "Сумма: 50000 рублей"
    )

    create_scan_pdf(
        f"{path}/{scan_pdf_name}",
        "Счёт №123 от 01.12.2026\n"
        "Покупатель: ООО Василёк, ИНН 7700000001\n"
        "Товар: Бумага А4 — 10 пачек\n"
        "Итого: 5000 рублей"
    )

    print(f"Тестовые PDF созданы в {path}/")