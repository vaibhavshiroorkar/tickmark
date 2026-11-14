"""Chunk embeddings in ChromaDB, searched one document at a time."""

from dataclasses import dataclass
from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_huggingface import HuggingFaceEmbeddings

from tickmark.ingest.chunking import Chunk
from tickmark.search.glossary import expand_query
from tickmark.search.keyword import KeywordIndex

# Chroma rejects very large add() calls; 500 also keeps memory flat.
_BATCH = 500
# Standard RRF constant (Cormack et al., 2009). It flattens the gap between
# rank 1 and rank 2 so one list cannot dominate the fused order.
_RRF_K = 60


@dataclass(frozen=True)
class SearchHit:
    chunk: Chunk
    # "vector": cosine similarity in [0, 1]. "keyword": raw BM25 score.
    # "both"/fused results: reciprocal-rank-fusion score.
    score: float
    source: str = "vector"


def rrf_merge(ranked_lists: list[list[Chunk]], k: int) -> list[tuple[Chunk, float]]:
    """Reciprocal rank fusion: each list adds 1 / (60 + rank) to a chunk.

    Uses ranks, not raw scores, because cosine similarity and BM25 scores are
    on different scales and cannot be added directly.
    """
    fused: dict[str, float] = {}
    by_id: dict[str, Chunk] = {}
    for ranked in ranked_lists:
        for rank, chunk in enumerate(ranked, start=1):
            fused[chunk.chunk_id] = fused.get(chunk.chunk_id, 0.0) + 1 / (_RRF_K + rank)
            by_id[chunk.chunk_id] = chunk
    order = sorted(fused, key=fused.get, reverse=True)  # stable: ties keep first-seen order
    return [(by_id[cid], fused[cid]) for cid in order[:k]]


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
        # BM25 indexes are built from Chroma on first use and kept in memory.
        self._keyword: dict[str, KeywordIndex] = {}

    def add_chunks(self, chunks: list[Chunk]) -> None:
        for doc_id in {c.doc_id for c in chunks}:
            self._keyword.pop(doc_id, None)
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

    def hybrid_search(self, doc_id: str, query: str, k: int = 6,
                      pool: int = 20) -> list[SearchHit]:
        """Vector and keyword search, `pool` results each, fused by rank.

        The query is first expanded with report wording (see glossary.py).
        """
        query = expand_query(query)
        vector = self.search(doc_id, query, k=pool)
        keyword = self._keyword_index(doc_id).search(query, k=pool)
        v_ids = {h.chunk.chunk_id for h in vector}
        kw_ids = {h.chunk.chunk_id for h in keyword}
        fused = rrf_merge([[h.chunk for h in vector], [h.chunk for h in keyword]], k)
        return [
            SearchHit(chunk, round(score, 5),
                      "both" if chunk.chunk_id in v_ids & kw_ids
                      else "vector" if chunk.chunk_id in v_ids else "keyword")
            for chunk, score in fused
        ]

    def _keyword_index(self, doc_id: str) -> KeywordIndex:
        if doc_id not in self._keyword:
            got = self._db.get(where={"doc_id": doc_id}, include=["documents", "metadatas"])
            chunks = [Chunk(cid, m["doc_id"], m["page_number"], text)
                      for cid, text, m in zip(got["ids"], got["documents"], got["metadatas"])]
            self._keyword[doc_id] = KeywordIndex(chunks)
        return self._keyword[doc_id]

    def delete_doc(self, doc_id: str) -> None:
        self._keyword.pop(doc_id, None)
        ids = self._db.get(where={"doc_id": doc_id}, include=[])["ids"]
        if ids:
            self._db.delete(ids=ids)
