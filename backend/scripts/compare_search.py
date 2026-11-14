"""Compare vector search and hybrid search on labelled queries.

A hit counts as relevant if its chunk text contains every answer string.
Scoring by page overstated quality: the model sees chunks, and a chunk from
the right page can still lack the figure. This is a small seed of the
evaluation set, not a benchmark.

Usage: uv run python scripts/compare_search.py <doc_id> [k ...]
"""

import sys

from tickmark.config import get_settings
from tickmark.search.store import VectorStore

# (question, strings the answer page must contain). Infosys AR 2024-25.
LABELLED = [
    ("What was consolidated revenue from operations in fiscal 2025?", ["1,62,990"]),
    ("What was the consolidated basic earnings per share?", ["64.50"]),
    ("What final dividend per share was recommended?", ["Final dividend", "22.00"]),
    ("What was the net profit for the year?", ["26,713"]),
    ("What is the employee attrition rate?", ["attrition"]),
    # Failed in the checkpoint 5 demo: the report says "Profit attributable to
    # owners of the Company", not "net profit".
    (("What was the consolidated net profit for fiscal 2025 and how did it change "
      "from fiscal 2024?"), ["26,713"]),
    ("consolidated net profit fiscal 2025", ["26,713"]),
    # Infosys has no borrowings; the answer is that it is debt-free.
    ("What were total borrowings at the end of fiscal 2025?", ["debt-free"]),
    ("What was EBITDA or operating profit in fiscal 2025?", ["operating profit"]),
    # Refused in the checkpoint 6 API demo although p10, p37, p78, p124 state it.
    ("How many employees did Infosys have at the end of fiscal 2025?", ["3,23,578"]),
]


def is_relevant(hit, must_have: list[str]) -> bool:
    return all(m.lower() in hit.chunk.text.lower() for m in must_have)


def main(doc_id: str, k: int, verbose: bool) -> None:
    s = get_settings()
    store = VectorStore(s.chroma_dir, s.embed_model)

    answered = {"vector": 0, "hybrid": 0}
    for question, must_have in LABELLED:
        if verbose:
            print(f"\n{question}")
        for name, hits in (("vector", store.search(doc_id, question, k=k)),
                           ("hybrid", store.hybrid_search(doc_id, question, k=k))):
            ranks = [r for r, h in enumerate(hits, 1) if is_relevant(h, must_have)]
            answered[name] += bool(ranks)
            if verbose:
                shown = " ".join(f"p{h.chunk.page_number}{'*' if is_relevant(h, must_have) else ''}"
                                 for h in hits)
                print(f"  {name:<7} first answer chunk at rank: {ranks[0] if ranks else '-':<3} {shown}")

    n = len(LABELLED)
    print(f"k={k:<3} answer chunk in top k:  vector {answered['vector']}/{n}   "
          f"hybrid {answered['hybrid']}/{n}")


if __name__ == "__main__":
    ks = [int(a) for a in sys.argv[2:]] or [6]
    for k in ks:
        main(sys.argv[1], k, verbose=len(ks) == 1)
