from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import faiss
import numpy as np

from .embeddings import Embedder


def index_path(app_data_dir: Path) -> Path:
    return app_data_dir / "faiss.index"


def build_index(app_data_dir: Path, embedder: Embedder, texts: List[str]) -> None:
    if not texts:
        return
    vectors = embedder.embed(texts)
    index = faiss.IndexFlatIP(vectors.shape[1])
    faiss.normalize_L2(vectors)
    index.add(vectors)
    faiss.write_index(index, str(index_path(app_data_dir)))


def load_index(app_data_dir: Path) -> faiss.IndexFlatIP | None:
    path = index_path(app_data_dir)
    if not path.exists():
        return None
    return faiss.read_index(str(path))


def retrieve(embedder: Embedder, index: faiss.IndexFlatIP, query: str, top_k: int) -> Tuple[np.ndarray, np.ndarray]:
    query_vec = embedder.embed([query])
    faiss.normalize_L2(query_vec)
    scores, indices = index.search(query_vec, top_k)
    return scores[0], indices[0]
