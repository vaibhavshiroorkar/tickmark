"""Chunk embeddings in ChromaDB, searched one document at a time."""

from pathlib import Path

import chromadb
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_huggingface import HuggingFaceEmbeddings

from tickmark.ingest.chunking import Chunk
from tickmark.search.fusion import SearchHit, rrf_merge
from tickmark.search.glossary import expand_query
from tickmark.search.keyword import KeywordIndex

# Chroma rejects very large add() calls; 500 also keeps memory flat.
_BATCH = 500


def _chunk(chunk_id: str, text: str, meta: dict) -> Chunk:
    """A chunk rebuilt from what Chroma stores."""
    return Chunk(chunk_id, meta["doc_id"], meta["page_number"], text)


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
            SearchHit(_chunk(doc.id, doc.page_content, doc.metadata), round(score, 4))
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
            chunks = [_chunk(cid, text, meta) for cid, text, meta in
                      zip(got["ids"], got["documents"], got["metadatas"], strict=True)]
            self._keyword[doc_id] = KeywordIndex(chunks)
        return self._keyword[doc_id]

    def delete_doc(self, doc_id: str) -> None:
        self._keyword.pop(doc_id, None)
        ids = self._db.get(where={"doc_id": doc_id}, include=[])["ids"]
        if ids:
            self._db.delete(ids=ids)
