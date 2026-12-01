from pathlib import Path
from fpdf import FPDF
import pymupdf
from PIL import Image, ImageFilter

FONT_PATH = "../tests/fonts/dejavu_sans/DejaVuSans.ttf"

TOPICS = [
    "поставка товара", "приёмка товара", "порядок оплаты", "хранение товара",
    "транспортировка товара", "ответственность сторон", "гарантийные обязательства",
    "порядок предъявления претензий", "обстоятельства непреодолимой силы",
    "конфиденциальность информации", "изменение условий договора", "расторжение договора",
]


def build_contract_text() -> str:
    parts = ["ДОГОВОР ПОСТАВКИ №45/2026", "г. Воронеж, 01 декабря 2026 года", ""]
    for s_idx, topic in enumerate(TOPICS, start=1):
        parts.append(f"РАЗДЕЛ {s_idx}. {topic.upper()}")
        for i_idx in range(1, 7):
            parts.append(
                f"{s_idx}.{i_idx}. Стороны согласовали, что {topic} осуществляется в порядке, "
                f"установленном настоящим договором и действующим законодательством Российской "
                f"Федерации, с учётом сроков и условий, указанных в приложении №{i_idx} к настоящему "
                f"договору, а также в спецификации, подписанной уполномоченными представителями сторон."
            )
        parts.append("")
    parts.append("ИНН поставщика: 7700000000")
    parts.append("Сумма договора: 44000 рублей")
    return "\n".join(parts)


def create_long_scan_pdf(path: str, dpi: int = 150) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", FONT_PATH)
    pdf.set_font("DejaVu", size=11)
    for line in build_contract_text().split("\n"):
        if line:
            pdf.multi_cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(3)

    temp_pdf = path.replace(".pdf", "_temp.pdf")
    pdf.output(temp_pdf)

    doc = pymupdf.open(temp_pdf)
    images = []
    for page_num in range(doc.page_count):
        page = doc[page_num]
        zoom = dpi / 72
        mat = pymupdf.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        img = img.filter(ImageFilter.GaussianBlur(radius=1))
        images.append(img)
    doc.close()

    first, *rest = images
    first.save(path, "PDF", save_all=True, append_images=rest)

    Path(temp_pdf).unlink()


if __name__ == "__main__":
    test_dir = "../tests/test_files"
    Path(test_dir).mkdir(exist_ok=True)
    out = f"{test_dir}/long_scan.pdf"
    create_long_scan_pdf(out)
    print(f"Создан {out}, символов: {len(build_contract_text())}")