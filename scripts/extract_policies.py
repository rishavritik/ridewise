
from pathlib import Path
from pypdf import PdfReader


PROJECT_ROOT = Path(__file__).resolve().parent.parent

POLICY_DIR = PROJECT_ROOT / "data" / "raw" / "policies"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed" / "policies"


def extract_policy(pdf_path: Path) -> str:
    reader = PdfReader(pdf_path)

    extracted_pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        extracted_pages.append(
            f"\n\n--- PAGE {page_number} ---\n\n{text}"
        )

    return "\n".join(extracted_pages)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    pdf_files = sorted(POLICY_DIR.glob("*.pdf"))

    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF documents found in {POLICY_DIR}"
        )

    print(f"Found {len(pdf_files)} policy documents.\n")

    for pdf_path in pdf_files:
        print("=" * 60)
        print(f"DOCUMENT: {pdf_path.name}")

        reader = PdfReader(pdf_path)
        content = extract_policy(pdf_path)

        output_path = OUTPUT_DIR / f"{pdf_path.stem}.txt"
        output_path.write_text(content, encoding="utf-8")

        print(f"PAGES: {len(reader.pages)}")
        print(f"EXTRACTED CHARACTERS: {len(content)}")
        print(f"SAVED TO: {output_path}")

        # Display a small preview for inspection.
        preview = content[:700]
        print("\nPREVIEW:")
        print(preview)

    print("\nPOLICY EXTRACTION COMPLETED.")


if __name__ == "__main__":
    main()
