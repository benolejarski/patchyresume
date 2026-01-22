from __future__ import annotations

from pathlib import Path
from typing import List

from docx import Document


def load_document(path: Path) -> Document:
    return Document(str(path))


def get_paragraph_texts(document: Document) -> List[str]:
    return [paragraph.text for paragraph in document.paragraphs]


def replace_paragraph_text(document: Document, index: int, new_text: str) -> None:
    paragraph = document.paragraphs[index]
    paragraph.text = new_text


def save_document(document: Document, path: Path) -> None:
    document.save(str(path))
