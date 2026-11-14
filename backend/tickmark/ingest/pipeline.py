"""PDF -> pages -> chunks -> Chroma, recorded in the registry."""

import argparse
import hashlib
import logging
import shutil
import time
from datetime import UTC, datetime
from pathlib import Path

from tickmark.config import get_settings
from tickmark.ingest.chunking import chunk_pages
from tickmark.ingest.extract import extract_pages
from tickmark.ingest.registry import DocRecord, DocRegistry
from tickmark.search.store import VectorStore

log = logging.getLogger(__name__)


def doc_id_for(pdf_path: Path) -> str:
    """Content hash, so the same file always gets the same id, whatever its name."""
    h = hashlib.sha256()
    with open(pdf_path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:12]


def ingest_pdf(pdf_path: Path, filename: str, store: VectorStore,
               registry: DocRegistry) -> DocRecord:
    doc_id = doc_id_for(pdf_path)
    if existing := registry.get(doc_id):
        log.info("%s already ingested as %s", filename, doc_id)
        return existing

    pages = extract_pages(pdf_path)  # raises InvalidPDFError before anything is stored
    chunks = chunk_pages(doc_id, pages)
    store.delete_doc(doc_id)  # clears leftovers from an ingest that crashed midway
    store.add_chunks(chunks)

    # Keep the original so the UI can open the cited page.
    doc_dir = registry.doc_dir(doc_id)
    doc_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_path, doc_dir / "source.pdf")

    record = DocRecord(doc_id, filename, len(pages), len(chunks),
                       datetime.now(UTC).isoformat(timespec="seconds"))
    # Registered last: a document is listed only once its vectors are stored.
    registry.add(record, pages)
    return record


def _demo() -> None:
    parser = argparse.ArgumentParser(description="Ingest a PDF and run raw searches.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--query", action="append", default=[],
                        help="search query (repeatable); no LLM involved")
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
    _demo()
