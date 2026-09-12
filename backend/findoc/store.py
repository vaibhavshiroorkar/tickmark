"""Chunk embeddings in ChromaDB, searched one document at a time."""

from dataclasses import dataclass
from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_huggingface import HuggingFaceEmbeddings

from findoc.chunking import Chunk

# Chroma rejects very large add() calls; 500 also keeps memory flat.
_BATCH = 500


@dataclass(frozen=True)
class SearchHit:
    chunk: Chunk
    score: float  # cosine similarity in [0, 1]; higher is closer


class VectorStore:
    def __init__(self, chroma_dir: Path, embed_model: str,
                 embeddings: Embeddings | None = None):
        # Normalised vectors make cosine similarity a plain dot product.
        self._embeddings = embeddings or HuggingFaceEmbeddings(
            model_name=embed_model, encode_kwargs={"normalize_embeddings": True})
        self._db = Chroma(
            collection_name="chunks",
            embedding_function=self._embeddings,
            persist_directory=str(chroma_dir),
            collection_metadata={"hnsw:space": "cosine"},
            client_settings=chromadb.config.Settings(anonymized_telemetry=False,
                                                     is_persistent=True),
        )

    def add_chunks(self, chunks: list[Chunk]) -> None:
        for i in range(0, len(chunks), _BATCH):
            batch = chunks[i:i + _BATCH]
            self._db.add_texts(
                texts=[c.text for c in batch],
                metadatas=[{"doc_id": c.doc_id, "page_number": c.page_number}
                           for c in batch],
                ids=[c.chunk_id for c in batch],
            )

    def search(self, doc_id: str, query: str, k: int = 6) -> list[SearchHit]:
        results = self._db.similarity_search_with_relevance_scores(
            query, k=k, filter={"doc_id": doc_id})
        return [
            SearchHit(Chunk(doc.id, doc.metadata["doc_id"], doc.metadata["page_number"],
                            doc.page_content), round(score, 4))
            for doc, score in results
        ]

    def delete_doc(self, doc_id: str) -> None:
        ids = self._db.get(where={"doc_id": doc_id}, include=[])["ids"]
        if ids:
            self._db.delete(ids=ids)
