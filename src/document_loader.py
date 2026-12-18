"""
document_loader.py - Reads PPTX, PDF and DOCX files and turns them into
small, labelled text "chunks" that can be searched.

Every chunk remembers where it came from (file name and slide/page number),
even if we choose not to show that to the user.
"""

from pathlib import Path

import pymupdf as fitz           # PyMuPDF, for PDFs
from docx import Document        # python-docx, for Word files
from pptx import Presentation    # python-pptx, for PowerPoint files
from pptx.enum.shapes import MSO_SHAPE_TYPE

from src import config

SUPPORTED_EXTENSIONS = {".pptx", ".pdf", ".docx"}


# ---------------------------------------------------------------------------
# PowerPoint
# ---------------------------------------------------------------------------
def _walk_shapes(shapes):
    """Yield every shape on a slide, including shapes hidden inside groups."""
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _walk_shapes(shape.shapes)
        else:
            yield shape


def load_pptx(path: Path) -> list[dict]:
    """Return one entry per slide: its title, all its text, tables and notes."""
    prs = Presentation(str(path))
    pages = []
    for number, slide in enumerate(prs.slides, start=1):
        title = ""
        if slide.shapes.title is not None and slide.shapes.title.has_text_frame:
            title = slide.shapes.title.text_frame.text.strip()

        parts = []
        for shape in _walk_shapes(slide.shapes):
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    parts.append(" | ".join(cells))
            elif shape.has_text_frame:
                text = shape.text_frame.text.strip()
                if text:
                    parts.append(text.replace("\n", " / "))

        # Speaker notes often hold the most useful detail.
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append("Notes: " + notes)

        if not title and parts:
            title = parts[0][:80]

        pages.append({"page": number, "title": title, "text": "\n".join(parts)})
    return pages


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------
def load_pdf(path: Path) -> list[dict]:
    """Return one entry per PDF page."""
    pages = []
    with fitz.open(str(path)) as pdf:
        for number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()
            first_line = text.split("\n", 1)[0][:80] if text else ""
            pages.append({"page": number, "title": first_line, "text": text})
    return pages


# ---------------------------------------------------------------------------
# Word
# ---------------------------------------------------------------------------
def load_docx(path: Path) -> list[dict]:
    """Word files have no pages, so we split them into sections at each heading."""
    doc = Document(str(path))
    sections, current_title, current_text = [], "Introduction", []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        if para.style.name.lower().startswith("heading"):
            if current_text:
                sections.append((current_title, current_text))
            current_title, current_text = text, []
        else:
            current_text.append(text)
    if current_text:
        sections.append((current_title, current_text))

    # Tables in Word files
    for table in doc.tables:
        rows = [" | ".join(c.text.strip() for c in row.cells) for row in table.rows]
        sections.append(("Table", rows))

    return [
        {"page": i, "title": title, "text": "\n".join(lines)}
        for i, (title, lines) in enumerate(sections, start=1)
    ]


# ---------------------------------------------------------------------------
# Splitting long pages into chunks
# ---------------------------------------------------------------------------
def _split_text(text: str, size: int, overlap: int) -> list[str]:
    """Cut long text into overlapping pieces, preferring to cut at line breaks."""
    if len(text) <= size:
        return [text]
    pieces, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            cut = text.rfind("\n", start + size // 2, end)
            if cut == -1:
                cut = text.rfind(". ", start + size // 2, end)
            if cut != -1:
                end = cut + 1
        pieces.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [p for p in pieces if p]


def load_document(path: Path, doc_type: str = "Research", doc_date: str = "") -> list[dict]:
    """
    Main entry point. Reads any supported file and returns a list of chunks:
        {"text": ..., "metadata": {source, page, location, title, doc_type, doc_date}}
    """
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pptx":
        pages, location = load_pptx(path), "Slide"
    elif ext == ".pdf":
        pages, location = load_pdf(path), "Page"
    elif ext == ".docx":
        pages, location = load_docx(path), "Section"
    else:
        raise ValueError(f"Unsupported file type '{ext}'. Use PPTX, PDF or DOCX.")

    chunks = []
    for page in pages:
        if len(page["text"]) < config.MIN_CHUNK_CHARS:
            continue  # skip blank or title-only slides/pages
        for piece in _split_text(page["text"], config.MAX_CHUNK_CHARS, config.CHUNK_OVERLAP):
            # Putting the title in front of every piece helps the search
            # match acronym-heavy questions (VGF, FDRE, MWh...).
            text = f"{page['title']}\n{piece}" if page["title"] and not piece.startswith(page["title"]) else piece
            chunks.append({
                "text": text,
                "metadata": {
                    "source": path.name,
                    "page": page["page"],
                    "location": location,
                    "title": page["title"][:200],
                    "doc_type": doc_type,
                    "doc_date": doc_date or "unknown",
                },
            })
    return chunks
