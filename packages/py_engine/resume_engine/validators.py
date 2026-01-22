from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List


TOOL_LEXICON = {
    "python",
    "java",
    "typescript",
    "react",
    "node",
    "aws",
    "docker",
    "kubernetes",
    "sql",
    "postgres",
    "mongodb",
    "tensorflow",
}


@dataclass
class ValidationResult:
    status: str
    details: Dict[str, str]


def extract_numbers(text: str) -> List[str]:
    return re.findall(r"\d+(?:\.\d+)?", text)


def extract_tools(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z\+\#\.]+", text.lower())
    return [token for token in tokens if token in TOOL_LEXICON]


def validate_output(
    before_text: str,
    after_text: str,
    constraints: Dict[str, object],
    job_desc_text: str,
) -> ValidationResult:
    details: Dict[str, str] = {}
    if not after_text.strip():
        details["empty"] = "Output was empty."
        return ValidationResult("red", details)

    min_len = int(constraints.get("min_length", 0))
    max_len = int(constraints.get("max_length", 500))
    if len(after_text) < min_len or len(after_text) > max_len:
        details["length"] = "Output violates hard length constraints."
        return ValidationResult("red", details)

    allow_numbers = bool(constraints.get("allow_numbers", False))
    before_numbers = set(extract_numbers(before_text))
    after_numbers = set(extract_numbers(after_text))
    new_numbers = after_numbers - before_numbers
    if new_numbers and not allow_numbers:
        details["numbers"] = "New numeric claims are not allowed."
        return ValidationResult("red", details)

    allowed_tools = {tool.lower() for tool in constraints.get("allowed_tools", [])}
    before_tools = set(extract_tools(before_text))
    after_tools = set(extract_tools(after_text))
    new_tools = {tool for tool in after_tools - before_tools if tool not in allowed_tools}
    if new_tools:
        details["tools"] = "New tools/tech not allowed."
        return ValidationResult("red", details)

    job_tokens = set(re.findall(r"[A-Za-z]{3,}", job_desc_text.lower()))
    after_tokens = set(re.findall(r"[A-Za-z]{3,}", after_text.lower()))
    overlap = len(job_tokens & after_tokens)
    if overlap < max(2, len(job_tokens) * 0.05):
        details["overlap"] = "Low overlap with job description keywords."
        return ValidationResult("yellow", details)

    length_delta = abs(len(after_text) - len(before_text))
    if length_delta > max(40, len(before_text) * 0.3):
        details["soft_length"] = "Soft length deviation detected."
        return ValidationResult("yellow", details)

    return ValidationResult("green", details)
