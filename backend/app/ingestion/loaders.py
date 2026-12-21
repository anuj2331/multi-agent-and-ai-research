from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}


def load_document(filename: str, content: bytes) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"Unsupported file type. Supported extensions: {supported}.")

    if extension == ".pdf":
        pages = PdfReader(BytesIO(content)).pages
        page_sections: list[str] = []
        for page_number, page in enumerate(pages, start=1):
            try:
                page_text = page.extract_text(extraction_mode="layout") or ""
            except TypeError:
                page_text = page.extract_text() or ""
            page_text = "\n".join(
                line.strip() for line in page_text.splitlines() if line.strip()
            )
            if page_text:
                page_sections.append(f"[Page {page_number}]\n{page_text}")
        text = "\n\n".join(page_sections)
    else:
        text = content.decode("utf-8-sig")

    if not text.strip():
        raise ValueError("The uploaded document contains no extractable text.")
    return text
