from pathlib import Path
from typing import Literal

from fpdf import FPDF
from PIL import Image
import pymupdf

FONT_PATH = "../tests/fonts/dejavu_sans/DejaVuSans.ttf"
OUTPUT_DIR = Path("../tests/test_files/generated")

COMPANIES = [
    {"name": "ООО «Ромашка»", "inn": "7700000001"},
    {"name": "ООО «Василёк»", "inn": "7700000002"},
    {"name": "АО «Техносервис»", "inn": "7700000003"},
    {"name": "ООО «Строймонтаж»", "inn": "7700000004"},
    {"name": "ООО «ЛогистикПро»", "inn": "7700000005"},
]

TOPICS = [
    "поставка канцелярских товаров",
    "аренда офисного помещения",
    "оказание IT-услуг",
    "поставка строительного оборудования",
    "транспортная логистика",
    "техническое обслуживание",
    "поставка медицинского оборудования",
    "клининговые услуги",
    "поставка продуктов питания",
    "разработка программного обеспечения",
]

CLAUSES = [
    "Стороны обязуются соблюдать условия настоящего договора.",
    "Все споры решаются путём переговоров, а при недостижении согласия — в арбитражном суде.",
    "Договор вступает в силу с момента подписания обеими сторонами.",
    "Изменения в договор вносятся только в письменной форме.",
    "Стороны несут ответственность в соответствии с действующим законодательством РФ.",
    "Форс-мажорные обстоятельства освобождают стороны от ответственности.",
    "Договор составлен в двух экземплярах, имеющих одинаковую юридическую силу.",
    "Приложение является неотъемлемой частью настоящего договора.",
]


def build_contract_text(
        topic: str,
        company: dict,
        contract_number: str,
        num_sections: int,
        num_clauses_per_section: int,
) -> str:
    parts = [
        f"ДОГОВОР №{contract_number}",
        f"Предмет: {topic}",
        f"Поставщик: {company['name']}",
        f"ИНН поставщика: {company['inn']}",
        "г. Воронеж, 01 декабря 2026 года",
        "",
    ]

    for s_idx in range(1, num_sections + 1):
        parts.append(f"РАЗДЕЛ {s_idx}. {topic.upper()} — часть {s_idx}")
        for c_idx in range(1, num_clauses_per_section + 1):
            clause_text = CLAUSES[(s_idx + c_idx) % len(CLAUSES)]
            parts.append(
                f"{s_idx}.{c_idx}. Стороны согласовали, что {topic} осуществляется "
                f"в порядке, установленном настоящим договором и действующим "
                f"законодательством Российской Федерации. {clause_text} "
                f"Данный пункт регулируется приложением №{c_idx} к настоящему договору."
            )
        parts.append("")

    parts.append(f"Итого сумма договора: {10000 * num_sections * num_clauses_per_section} рублей")
    parts.append(f"ИНН: {company['inn']}")
    return "\n".join(parts)


def create_native_pdf(path: str, text: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", FONT_PATH)
    pdf.set_font("DejaVu", size=11)
    for line in text.split("\n"):
        if line:
            pdf.multi_cell(0, 6, line, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(3)
    pdf.output(path)


def create_scan_pdf(path: str, text: str, dpi: int = 150) -> None:
    temp_pdf = path.replace(".pdf", "_temp.pdf")
    create_native_pdf(temp_pdf, text)

    doc = pymupdf.open(temp_pdf)
    images = []
    for page_num in range(doc.page_count):
        page = doc[page_num]
        zoom = dpi / 72
        mat = pymupdf.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        images.append(img)
    doc.close()

    first, *rest = images
    first.save(path, "PDF", save_all=True, append_images=rest)
    Path(temp_pdf).unlink()


def generate_documents():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []

    doc_index = 0
    for topic in TOPICS:
        for size_label, (num_sections, num_clauses) in [
            ("short", (3, 3)),
            ("long", (12, 6)),
        ]:
            company = COMPANIES[doc_index % len(COMPANIES)]
            contract_number = f"{100 + doc_index}/2026"

            doc_type: Literal["native", "scan"] = (
                "native" if doc_index % 2 == 0 else "scan"
            )

            text = build_contract_text(
                topic=topic,
                company=company,
                contract_number=contract_number,
                num_sections=num_sections,
                num_clauses_per_section=num_clauses,
            )

            filename = f"doc_{doc_index:02d}_{size_label}_{doc_type}.pdf"
            filepath = OUTPUT_DIR / filename

            if doc_type == "native":
                create_native_pdf(str(filepath), text)
            else:
                create_scan_pdf(str(filepath), text)

            manifest.append({
                "filename": filename,
                "type": doc_type,
                "size": size_label,
                "topic": topic,
                "contract_number": contract_number,
                "inn": company["inn"],
                "counterparty_name": company["name"],
                "char_count": len(text),
            })

            print(f"  [{doc_index + 1:2d}/20] {filename} — {doc_type}, {size_label}, {len(text)} симв.")
            doc_index += 1

    return manifest


def save_manifest(manifest: list[dict]) -> None:
    import json
    manifest_path = OUTPUT_DIR / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"\nМанифест сохранён: {manifest_path}")


if __name__ == "__main__":
    print("Генерация 20 тестовых документов...")
    manifest = generate_documents()
    save_manifest(manifest)
    print(f"\nГотово. Создано {len(manifest)} документов в {OUTPUT_DIR}")
    print(f"Всего символов: {sum(m['char_count'] for m in manifest)}")
