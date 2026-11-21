"""Build-time step for the Space: ingest the demo report and install its snapshot.

Run: python seed.py <report.pdf> <metrics.json> <data_dir>
Uses the store and registry directly: settings would demand a Gemini key,
which the image build does not have and does not need.
"""

import json
import sys
from pathlib import Path

from tickmark.config import DEFAULT_EMBED_MODEL
from tickmark.ingest.pipeline import ingest_pdf
from tickmark.ingest.registry import DocRegistry
from tickmark.search.store import VectorStore


def main(pdf: Path, metrics: Path, data_dir: Path) -> None:
    store = VectorStore(data_dir / "chroma", DEFAULT_EMBED_MODEL)
    registry = DocRegistry(data_dir / "docs")
    record = ingest_pdf(pdf, pdf.name, store, registry)
    registry.save_metrics(record.doc_id, json.loads(metrics.read_text(encoding="utf-8")))
    print(f"seeded {record.filename} as {record.doc_id}: {record.pages} pages, "
          f"{record.chunks} chunks")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*map(Path, sys.argv[1:]))
