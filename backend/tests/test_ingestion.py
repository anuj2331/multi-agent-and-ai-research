import pytest

from app.ingestion.chunking import split_text
from app.ingestion.loaders import load_document


def test_text_loader_decodes_utf8_with_bom() -> None:
    assert load_document("notes.txt", b"\xef\xbb\xbfResearch notes") == "Research notes"


def test_text_loader_rejects_unsupported_extensions() -> None:
    with pytest.raises(ValueError, match="Unsupported file type"):
        load_document("notes.docx", b"not supported")


def test_chunking_keeps_short_text_in_one_chunk() -> None:
    assert split_text("A short research note.") == ["A short research note."]


def test_pdf_loader_preserves_page_boundaries(monkeypatch) -> None:
    class StubPage:
        def __init__(self, text: str) -> None:
            self.text = text

        def extract_text(self, **kwargs) -> str:
            assert kwargs.get("extraction_mode") == "layout"
            return self.text

    class StubPdfReader:
        def __init__(self, stream) -> None:
            self.pages = [
                StubPage("Chapter 1\nAUM 2026"),
                StubPage("  Chapter 2  \n\n Growth 25%"),
            ]

    monkeypatch.setattr("app.ingestion.loaders.PdfReader", StubPdfReader)

    text = load_document("report.pdf", b"fake-pdf")

    assert "[Page 1]" in text
    assert "[Page 2]" in text
    assert "AUM 2026" in text
    assert "Growth 25%" in text
