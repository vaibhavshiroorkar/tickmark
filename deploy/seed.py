"""Build-time step for the demo image: fetch the demo report, ingest it and
install its recorded snapshot.

Run: python seed.py <data_dir>

The files live on the repo's `demo-data` release, because the report is not in
git and infosys.com refuses automated downloads (HTTP 403, checked
2026-12-10). Each download must match its SHA-256, so a changed file fails the
build. Uses the store and registry directly: settings would demand a Gemini
key, which the build does not have and does not need.
"""

import hashlib
import json
import sys
import tempfile
import urllib.request
from pathlib import Path

from tickmark.config import DEFAULT_EMBED_MODEL
from tickmark.ingest.pipeline import ingest_pdf
from tickmark.ingest.registry import DocRegistry
from tickmark.search.store import VectorStore

RELEASE = "https://github.com/vaibhavshiroorkar/Tickmark/releases/download/demo-data"
REPORT = ("infosys-ar-25.pdf", "a2b9acdfbe79586ffdbe1780c4f14e5b2630743a4c81ee626f812f4c2fff1b44")
SNAPSHOT = ("metrics.json", "c07683fae75e09715358df378119f28e14ad57aa21d6e1f29f68d03162327865")


def fetch(name: str, sha256: str, into: Path) -> Path:
    path = into / name
    with urllib.request.urlopen(f"{RELEASE}/{name}", timeout=120) as r:
        path.write_bytes(r.read())
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if got != sha256:
        raise RuntimeError(f"{name}: SHA-256 {got} does not match the expected {sha256}")
    return path


def main(data_dir: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        pdf = fetch(*REPORT, Path(tmp))
        snapshot = fetch(*SNAPSHOT, Path(tmp))
        store = VectorStore(data_dir / "chroma", DEFAULT_EMBED_MODEL)
        registry = DocRegistry(data_dir / "docs")
        record = ingest_pdf(pdf, pdf.name, store, registry)
        registry.save_metrics(record.doc_id, json.loads(snapshot.read_text(encoding="utf-8")))
    print(f"seeded {record.filename} as {record.doc_id}: {record.pages} pages, "
          f"{record.chunks} chunks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
