"""Compare vector search and hybrid search on labelled queries.

A hit counts as relevant if its page contains every answer string. This is a
small seed of the evaluation set, not a benchmark.

Usage: uv run python scripts/compare_search.py <doc_id>
"""

import sys

from findoc.config import get_settings
from findoc.registry import DocRegistry
from findoc.store import VectorStore

# (question, strings the answer page must contain). Infosys AR 2024-25.
LABELLED = [
    ("What was consolidated revenue from operations in fiscal 2025?", ["1,62,990"]),
    ("What was the consolidated basic earnings per share?", ["64.50"]),
    ("What final dividend per share was recommended?", ["Final dividend", "22.00"]),
    ("What was the net profit for the year?", ["26,713"]),
    ("What is the employee attrition rate?", ["attrition"]),
]
K = 6


def first_relevant_rank(hits, relevant_pages: set[int]) -> int | None:
    for rank, h in enumerate(hits, start=1):
        if h.chunk.page_number in relevant_pages:
            return rank
    return None


def main(doc_id: str) -> None:
    s = get_settings()
    store = VectorStore(s.chroma_dir, s.embed_model)
    pages = DocRegistry(s.docs_dir).page_texts(doc_id)

    totals = {"vector": [0, 0], "hybrid": [0, 0]}  # [queries answered in top K, hits]
    for question, must_have in LABELLED:
        relevant = {n for n, t in pages.items()
                    if all(m.lower() in t.lower() for m in must_have)}
        print(f"\n{question}\n  answer pages: {sorted(relevant)}")
        for name, hits in (("vector", store.search(doc_id, question, k=K)),
                           ("hybrid", store.hybrid_search(doc_id, question, k=K))):
            rank = first_relevant_rank(hits, relevant)
            n_rel = sum(h.chunk.page_number in relevant for h in hits)
            totals[name][0] += rank is not None
            totals[name][1] += n_rel
            pages_shown = " ".join(
                f"p{h.chunk.page_number}{'*' if h.chunk.page_number in relevant else ''}"
                for h in hits)
            print(f"  {name:<7} first relevant rank: {rank or '-':<3} "
                  f"relevant {n_rel}/{K}   {pages_shown}")

    n = len(LABELLED)
    print(f"\nTop-{K} summary over {n} questions (* = page contains the answer):")
    for name, (answered, rel) in totals.items():
        print(f"  {name:<7} questions with an answer page: {answered}/{n}, "
              f"relevant chunks: {rel}/{n * K}")


if __name__ == "__main__":
    main(sys.argv[1])
