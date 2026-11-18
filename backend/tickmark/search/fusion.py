"""Search results, and merging two ranked lists into one."""

from dataclasses import dataclass

from tickmark.ingest.chunking import Chunk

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
