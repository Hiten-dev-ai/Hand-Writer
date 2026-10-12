"""Load text from documents supported by the headless handwriting workflow."""

from pathlib import Path

SUPPORTED_EXTENSIONS = {".docx", ".pdf", ".txt", ".md", ".markdown"}


class DocumentLoadError(ValueError):
    """Raised when a document cannot provide printable text."""


def load_document_blocks(path: str | Path) -> list[dict]:
    """Keep DOCX headings, tables, and inline images as renderable blocks."""
    source = Path(path)
    if source.suffix.lower() != ".docx":
        return [{"type": "raw_text", "text": load_document_text(source)}]
    from docx import Document
    from docx.oxml.ns import qn
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    try:
        document = Document(source)
        blocks = []
        for child in document.element.body.iterchildren():
            if child.tag.endswith("}tbl"):
                rows = [[cell.text.replace("\n", " ") for cell in row.cells] for row in Table(child, document).rows]
                # Older sample documents used explicit separator cells.
                keep = [i for i in range(max((len(row) for row in rows), default=0))
                        if not all(i < len(row) and row[i].strip() == "|" for row in rows)]
                blocks.append({"type": "table", "rows": [[row[i] if i < len(row) else "" for i in keep] for row in rows]})
            elif child.tag.endswith("}p"):
                paragraph = Paragraph(child, document)
                style = paragraph.style.name if paragraph.style else ""
                if paragraph.text.strip():
                    kind = "heading1" if style == "Title" or style == "Heading 1" else "heading2" if style.startswith("Heading") else "body"
                    blocks.append({"type": kind, "text": paragraph.text})
                for blip in child.xpath(".//a:blip"):
                    relation = blip.get(qn("r:embed"))
                    if relation in document.part.related_parts:
                        blocks.append({"type": "image", "data": document.part.related_parts[relation].blob})
        if not blocks:
            raise DocumentLoadError(f"No printable content found in {source.name}.")
        return blocks
    except DocumentLoadError:
        raise
    except Exception as exc:
        raise DocumentLoadError(f"Could not read {source.name}: {exc}") from exc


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
