"""Load text from documents supported by the headless handwriting workflow."""

from pathlib import Path

SUPPORTED_EXTENSIONS = {".docx", ".pdf", ".txt", ".md", ".markdown"}


class DocumentLoadError(ValueError):
    """Raised when a document cannot provide printable text."""


def load_document_text(path: str | Path) -> str:
    """Extract document text while preserving paragraph and page breaks."""
    source = Path(path)
    suffix = source.suffix.lower()

    try:
        if suffix in {".txt", ".md", ".markdown"}:
            text = source.read_text(encoding="utf-8-sig")
        elif suffix == ".docx":
            text = _load_docx(source)
        elif suffix == ".pdf":
            text = _load_pdf(source)
        else:
            raise DocumentLoadError(f"Unsupported document format: {suffix or '(no extension)'}")
    except DocumentLoadError:
        raise
    except Exception as exc:
        raise DocumentLoadError(f"Could not read {source.name}: {exc}") from exc

    text = text.replace("\x00", "").strip()
    if not text:
        detail = " Scanned PDFs need OCR, which is not configured." if suffix == ".pdf" else ""
        raise DocumentLoadError(f"No extractable text found in {source.name}.{detail}")
    return text


def _load_docx(path: Path) -> str:
    from docx import Document
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    document = Document(path)
    blocks = []
    for child in document.element.body.iterchildren():
        if child.tag.endswith("}p"):
            blocks.append(Paragraph(child, document).text)
        elif child.tag.endswith("}tbl"):
            table = Table(child, document)
            for row in table.rows:
                blocks.append("\t".join(cell.text.replace("\n", " ") for cell in row.cells))
    return "\n".join(blocks)


def _load_pdf(path: Path) -> str:
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(str(path))
    pages = []
    try:
        for page in document:
            text_page = page.get_textpage()
            try:
                pages.append(text_page.get_text_range())
            finally:
                text_page.close()
                page.close()
    finally:
        document.close()
    return "\n\n".join(pages)
