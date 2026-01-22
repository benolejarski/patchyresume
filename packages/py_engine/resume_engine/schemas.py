from __future__ import annotations

from typing import Any, List, Optional
from pydantic import BaseModel, Field


class ConstraintSpec(BaseModel):
    min_length: int = Field(default=0, ge=0)
    max_length: int = Field(default=500, gt=0)
    allow_numbers: bool = False
    allowed_tools: List[str] = Field(default_factory=list)


class RetrievalSpec(BaseModel):
    top_k: int = Field(default=5, gt=0)


class PatchSpec(BaseModel):
    id: int
    label: str
    color: str
    prompt_template: str
    anchor_spec: dict[str, Any]
    constraints: ConstraintSpec
    retrieval: RetrievalSpec


class ModelSpec(BaseModel):
    embedding_model: str
    generation_model: str
    base_url: Optional[str] = None


class RunSpec(BaseModel):
    resume_id: int
    patches: List[PatchSpec]
    models: ModelSpec
    provider: str = "openai"
