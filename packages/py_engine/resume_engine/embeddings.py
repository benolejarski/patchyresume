from __future__ import annotations

import hashlib
from typing import Iterable, List, Optional

import numpy as np
from openai import OpenAI


class Embedder:
    def embed(self, texts: Iterable[str]) -> np.ndarray:
        raise NotImplementedError


class LocalHashEmbedder(Embedder):
    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def embed(self, texts: Iterable[str]) -> np.ndarray:
        vectors = []
        for text in texts:
            digest = hashlib.sha256(text.encode('utf-8')).digest()
            seed = int.from_bytes(digest[:4], 'little')
            rng = np.random.default_rng(seed)
            vec = rng.normal(size=self.dim).astype('float32')
            vec /= np.linalg.norm(vec) + 1e-8
            vectors.append(vec)
        return np.vstack(vectors)


class OpenAIEmbedder(Embedder):
    def __init__(self, api_key: str, model: str, base_url: Optional[str] = None) -> None:
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def embed(self, texts: Iterable[str]) -> np.ndarray:
        response = self.client.embeddings.create(model=self.model, input=list(texts))
        vectors = [np.array(item.embedding, dtype='float32') for item in response.data]
        return np.vstack(vectors)
