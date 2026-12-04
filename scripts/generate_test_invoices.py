import json
import random
from pathlib import Path
from typing import Literal

from fpdf import FPDF
from PIL import Image
import pymupdf

FONT_PATH = "../tests/fonts/dejavu_sans/DejaVuSans.ttf"
GENERATED_DIR = Path("../tests/test_files/generated")
INVOICES_DIR = GENERATED_DIR / "invoices"

random.seed(42)


def load_manifest() -> list[dict]:
    manifest_path = GENERATED_DIR / "manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_invoice_text(
    invoice_number: str,
    inn: str,
    total_amount: float,
    topic: str,
    counterparty_name: str,
) -> str:
    return (
        f"СЧЁТ №{invoice_number}\n"
        f"Дата: 15 декабря 2026 года\n"
        f"Поставщик: {counterparty_name}\n"
        f"ИНН: {inn}\n"
        f"Предмет: {topic}\n"
        f"Сумма: {total_amount:.2f} рублей\n"
        f"Оплата в течение 10 банковских дней.\n"
    )


def create_native_pdf(path: str, text: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("DejaVu", "", FONT_PATH)
    pdf.set_font("DejaVu", size=12)
    for line in text.split("\n"):
        if line:
            pdf.multi_cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.ln(4)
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


def generate_invoices():
    manifest = load_manifest()
    INVOICES_DIR.mkdir(parents=True, exist_ok=True)

    doc_indices = [random.randint(0, len(manifest) - 1) for _ in range(40)]

    invoice_manifest = []

    for idx, doc_idx in enumerate(doc_indices):
        doc = manifest[doc_idx]
        invoice_number = f"INV-{2000 + idx:04d}"
        inn = doc["inn"]
        contract_sum = 10000 * (3 if doc["size"] == "short" else 12) * (3 if doc["size"] == "short" else 6)
        total_amount = round(contract_sum * random.uniform(0.1, 0.3), 2)

        doc_type: Literal["native", "scan"] = random.choice(["native", "scan"])

        text = build_invoice_text(
            invoice_number=invoice_number,
            inn=inn,
            total_amount=total_amount,
            topic=doc["topic"],
            counterparty_name=doc["counterparty_name"],
        )

        filename = f"invoice_{idx:02d}_{doc_type}.pdf"
        filepath = INVOICES_DIR / filename

        if doc_type == "native":
            create_native_pdf(str(filepath), text)
        else:
            create_scan_pdf(str(filepath), text)

        invoice_manifest.append({
            "filename": filename,
            "type": doc_type,
            "invoice_number": invoice_number,
            "inn": inn,
            "total_amount": total_amount,
            "topic": doc["topic"],
            "counterparty_name": doc["counterparty_name"],
            "linked_contract": doc["contract_number"],
            "char_count": len(text),
        })

        print(f"  [{idx + 1:2d}/40] {filename} — {doc_type}, ИНН: {inn}, сумма: {total_amount:.2f}")

    return invoice_manifest


def save_manifest(invoice_manifest: list[dict]) -> None:
    manifest_path = INVOICES_DIR / "manifest_invoices.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(invoice_manifest, f, ensure_ascii=False, indent=2)
    print(f"\nМанифест чеков сохранён: {manifest_path}")


if __name__ == "__main__":
    print("Генерация 40 тестовых чеков...")
    invoice_manifest = generate_invoices()
    save_manifest(invoice_manifest)
    print(f"\nГотово. Создано {len(invoice_manifest)} чеков в {INVOICES_DIR}")
    print(f"Всего символов: {sum(m['char_count'] for m in invoice_manifest)}")