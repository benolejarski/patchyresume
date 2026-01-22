from pathlib import Path

from docx import Document

from resume_engine.anchors import build_anchor_spec, resolve_anchor
from resume_engine.docx_utils import get_paragraph_texts, load_document


def test_anchor_resolution_survives_minor_change(tmp_path: Path):
    docx_path = tmp_path / "sample_resume.docx"
    document = Document()
    document.add_paragraph("Senior Software Engineer with 5 years of experience.")
    document.add_paragraph("Built scalable APIs in Python and TypeScript.")
    document.add_paragraph("Led a team delivering cloud migrations.")
    document.save(docx_path)

    doc = load_document(docx_path)
    paragraphs = get_paragraph_texts(doc)

    anchor = build_anchor_spec(1, paragraphs[1])
    modified = paragraphs.copy()
    modified[1] = "Built scalable APIs in Python and TypeScript at scale."

    resolved = resolve_anchor(modified, anchor)
    assert resolved == 1
