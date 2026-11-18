"""Ingest a PDF into the local store, then run raw searches (no LLM).

Run: uv run python scripts/ingest.py report.pdf --query "net profit" --query "basic EPS"
"""

import argparse
import logging
import time
from pathlib import Path

from tickmark.config import get_settings
from tickmark.ingest.pipeline import ingest_pdf
from tickmark.ingest.registry import DocRegistry
from tickmark.search.store import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--query", action="append", default=[],
                        help="search query (repeatable)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    s = get_settings()
    store = VectorStore(s.chroma_dir, s.embed_model)
    registry = DocRegistry(s.docs_dir)

    start = time.perf_counter()
    rec = ingest_pdf(args.pdf, args.pdf.name, store, registry)
    print(f"{rec.filename} -> doc_id {rec.doc_id}: {rec.pages} pages, "
          f"{rec.chunks} chunks ({time.perf_counter() - start:.1f}s)")

    for q in args.query:
        start = time.perf_counter()
        hits = store.search(rec.doc_id, q, k=5)
        print(f"\n=== {q!r} ({(time.perf_counter() - start) * 1000:.0f} ms)")
        for h in hits:
            snippet = " ".join(h.chunk.text.split())[:110]
            print(f"  p{h.chunk.page_number:<4} {h.score:.3f}  {snippet}")


if __name__ == "__main__":
    main()
