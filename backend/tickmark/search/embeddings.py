"""Sentence embeddings through fastembed (ONNX Runtime), not PyTorch.

Same MiniLM model, same vectors (cosine 1.000000 against sentence-transformers
on four queries), at about a third of the memory: 237 MB for the whole app
process against 696 MB with PyTorch. That fits a 512 MB free host. See the
hosting entry in docs/DECISIONS.md.
"""

import numpy as np
from fastembed import TextEmbedding
from langchain_core.embeddings import Embeddings


class FastEmbedEmbeddings(Embeddings):
    """Unit-length vectors, so cosine similarity is a dot product."""

    def __init__(self, model_name: str):
        # fastembed caches the model under FASTEMBED_CACHE_PATH when it is set.
        self._model = TextEmbedding(model_name)

    def _embed(self, texts: list[str]) -> list[list[float]]:
        vectors = np.array(list(self._model.embed(texts)))
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors.tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts) if texts else []

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0]
