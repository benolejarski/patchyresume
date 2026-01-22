from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz


def fingerprint(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]


@dataclass
class AnchorSpec:
    paragraph_index: int
    prefix: str
    suffix: str
    fingerprint: str
    heading: Optional[str] = None
    tag: Optional[str] = None

    def to_dict(self) -> dict[str, str | int | None]:
        return {
            "paragraph_index": self.paragraph_index,
            "prefix": self.prefix,
            "suffix": self.suffix,
            "fingerprint": self.fingerprint,
            "heading": self.heading,
            "tag": self.tag,
        }


def build_anchor_spec(paragraph_index: int, text: str, heading: Optional[str] = None) -> AnchorSpec:
    tokens = text.split()
    prefix = " ".join(tokens[:5])
    suffix = " ".join(tokens[-5:]) if tokens else ""
    return AnchorSpec(
        paragraph_index=paragraph_index,
        prefix=prefix,
        suffix=suffix,
        fingerprint=fingerprint(text),
        heading=heading,
    )


def resolve_anchor(paragraphs: list[str], anchor: AnchorSpec) -> Optional[int]:
    if anchor.tag:
        for index, text in enumerate(paragraphs):
            if anchor.tag in text:
                return index

    if 0 <= anchor.paragraph_index < len(paragraphs):
        candidate = paragraphs[anchor.paragraph_index]
        score = fuzz.partial_ratio(anchor.prefix, candidate)
        if score >= 70:
            return anchor.paragraph_index

    best_index = None
    best_score = 0
    for idx, text in enumerate(paragraphs):
        score = (fuzz.partial_ratio(anchor.prefix, text) + fuzz.partial_ratio(anchor.suffix, text)) / 2
        if score > best_score:
            best_score = score
            best_index = idx

    if best_score >= 65:
        return best_index
    return None
