"""
brief_generator.py - Creates structured research briefs and saves them as
Word (.docx) files.
"""

import re
from datetime import datetime
from io import BytesIO

from docx import Document
from docx.shared import Pt, RGBColor

from src import config, llm, prompts, vector_store

BRIEF_SYSTEM = ("You are a senior research analyst at a cleantech lending institution. "
                "You write accurate, well-structured internal research briefs grounded "
                "strictly in the supplied extracts.")


def generate_brief(topic: str, sources: list[str] | None = None) -> tuple[str, list[dict]]:
    """
    topic   = what the brief is about (e.g. "VGF scheme for BESS")
    sources = optionally limit to specific documents (e.g. one uploaded guideline)
    Returns (brief_markdown, chunks_used)
    """
    query = f"{topic} overview provisions economics risks policy lender"
    chunks = vector_store.search(query, k=config.BRIEF_TOP_K, sources=sources)
    if not chunks:
        raise llm.LLMError("No relevant content found in the knowledge base for this topic.")
    messages = [{"role": "user", "content": prompts.build_brief_message(topic, chunks)}]
    brief = llm.chat(BRIEF_SYSTEM, messages, max_tokens=config.MAX_BRIEF_TOKENS)
    return brief, chunks


# ---------------------------------------------------------------------------
# Word export
# ---------------------------------------------------------------------------
def _add_inline(paragraph, text: str) -> None:
    """Write text into a Word paragraph, turning **bold** markdown into bold."""
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part:
            paragraph.add_run(part)


def brief_to_docx(title: str, brief_markdown: str) -> bytes:
    """Convert the markdown brief into a formatted Word document."""
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)

    heading = doc.add_heading(title, level=0)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    meta = doc.add_paragraph()
    meta.add_run(f"BESS Intelligence Assistant · Internal research brief · "
                 f"{datetime.now().strftime('%d %B %Y')}").italic = True

    for line in brief_markdown.splitlines():
        s = line.strip()
        if not s or s in ("---", "***"):
            continue
        if s.startswith("|"):
            if set(s) <= set("|-: "):
                continue  # table divider row
            cells = [c.strip() for c in s.strip("|").split("|")]
            _add_inline(doc.add_paragraph(), "  ·  ".join(cells))
        elif s.startswith("### "):
            doc.add_heading(s[4:].strip("* "), level=3)
        elif s.startswith("## "):
            doc.add_heading(s[3:].strip("* "), level=2)
        elif s.startswith("# "):
            doc.add_heading(s[2:].strip("* "), level=1)
        elif s[:2] in ("- ", "* ", "• "):
            _add_inline(doc.add_paragraph(style="List Bullet"), s[2:])
        elif re.match(r"^\d+[.)] ", s):
            _add_inline(doc.add_paragraph(style="List Number"), re.sub(r"^\d+[.)] ", "", s))
        else:
            _add_inline(doc.add_paragraph(), s)

    doc.add_paragraph()
    note = doc.add_paragraph()
    note.add_run("AI-generated research support for internal discussion. Not credit, legal or "
                 "investment advice. Verify current policy and figures from official sources.").italic = True

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def save_brief(title: str, docx_bytes: bytes) -> str:
    """Save the Word file in data/briefs and return its file name."""
    safe = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")[:60] or "brief"
    name = f"{datetime.now().strftime('%Y%m%d_%H%M')}_{safe}.docx"
    (config.BRIEFS_DIR / name).write_bytes(docx_bytes)
    return name
