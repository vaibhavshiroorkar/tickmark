"""Extract and chunk a PDF, then print what a report looks like to the pipeline.

Run: uv run python scripts/inspect_pdf.py report.pdf --find "Revenue from operations" --page 30
"""

import argparse
import statistics
import time
from pathlib import Path

from tickmark.ingest.chunking import chunk_pages
from tickmark.ingest.extract import extract_pages


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--find", default="Revenue from operations",
                        help="show the first pages containing this text")
    parser.add_argument("--page", type=int, default=30, help="page to show chunks for")
    args = parser.parse_args()

    start = time.perf_counter()
    pages = extract_pages(args.pdf)
    secs = time.perf_counter() - start

    empty = [p.page_number for p in pages if p.method == "empty"]
    chars = sum(len(p.text) for p in pages)
    print(f"{args.pdf.name}: {len(pages)} pages, {chars:,} chars, {secs:.1f}s")
    print(f"empty pages ({len(empty)}): {empty[:20]}{' ...' if len(empty) > 20 else ''}")

    hits = [p for p in pages if args.find.lower() in p.text.lower()]
    print(f"\npages containing {args.find!r}: {[p.page_number for p in hits][:15]}")
    for p in hits[:2]:
        i = p.text.lower().index(args.find.lower())
        print(f"\n--- page {p.page_number} ---\n{p.text[max(0, i - 100): i + 300]}")

    chunks = chunk_pages("demo", pages)
    lengths = [len(c.text) for c in chunks]
    per_page: dict[int, int] = {}
    for c in chunks:
        per_page[c.page_number] = per_page.get(c.page_number, 0) + 1
    print(f"\n{len(chunks)} chunks from {len(per_page)} pages")
    print(f"chars per chunk: median {statistics.median(lengths):.0f}, "
          f"min {min(lengths)}, max {max(lengths)}")
    print(f"chunks per page: median {statistics.median(per_page.values()):.0f}, "
          f"max {max(per_page.values())}")
    for c in (c for c in chunks if c.page_number == args.page):
        print(f"\n--- {c.chunk_id} ({len(c.text)} chars) ---\n{c.text[:160]} ... {c.text[-120:]}")


if __name__ == "__main__":
    main()
