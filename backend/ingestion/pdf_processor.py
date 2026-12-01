
import fitz
from pathlib import Path


def extract_pdf_pages(file_path: str):

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError("PDF file not found")

    extracted_pages = []

    with fitz.open(pdf_path) as pdf:

        if pdf.is_encrypted:
            raise ValueError("Password-protected PDFs are not supported yet")

        for page_index, page in enumerate(pdf):

            text = page.get_text("text").strip()

            if text:
                extracted_pages.append({
                    "page_number": page_index + 1,
                    "page_text": text
                })

    if not extracted_pages:
        raise ValueError(
            "No readable text found. This PDF may contain scanned images."
        )

    return extracted_pages
