"""Ask questions about an ingested report from the command line (uses Gemini).

Run: uv run python scripts/ask.py <doc_id> "What was net profit?"
"""

import argparse
import time

from tickmark.answer.llm import make_answer_llm
from tickmark.answer.rag import answer_question
from tickmark.config import get_settings
from tickmark.search.store import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("doc_id")
    parser.add_argument("questions", nargs="+")
    args = parser.parse_args()

    s = get_settings()
    store = VectorStore(s.chroma_dir, s.embed_model)
    llm = make_answer_llm(s)
    for q in args.questions:
        start = time.perf_counter()
        a = answer_question(store, llm, args.doc_id, q)
        secs = time.perf_counter() - start
        retrieved = sorted({h.chunk.page_number for h in a.sources})
        print(f"\nQ: {q}\nA: {a.answer}")
        print(f"   citations: {a.citations}  insufficient: {a.insufficient}  "
              f"retrieved pages: {retrieved}  ({secs:.1f}s)")


if __name__ == "__main__":
    main()
