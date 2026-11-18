"""A small JSON registry of ingested documents and their full page text.

Chroma holds chunks for search. The number check needs whole pages, so the
full text of every page is kept here too, next to the original PDF and the
cached snapshot.
"""

# Annotations are read lazily: DocRegistry.list would otherwise shadow the
# builtin in list[dict] inside the class body.
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from tickmark.ingest.extract import Page


@dataclass(frozen=True)
class DocRecord:
    doc_id: str
    filename: str
    pages: int
    chunks: int
    created_at: str  # ISO 8601, UTC


def _write_json_atomic(path: Path, data) -> None:
    """Write to a temp file, then rename, so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


class DocRegistry:
    def __init__(self, root: Path):
        self.root = Path(root)
        self._index_path = self.root / "docs.json"
        self._docs: dict[str, DocRecord] = {}
        if self._index_path.exists():
            raw = json.loads(self._index_path.read_text(encoding="utf-8"))
            self._docs = {d["doc_id"]: DocRecord(**d) for d in raw}

    def doc_dir(self, doc_id: str) -> Path:
        return self.root / doc_id

    def add(self, record: DocRecord, pages: list[Page]) -> None:
        _write_json_atomic(self.doc_dir(record.doc_id) / "pages.json",
                           [asdict(p) for p in pages])
        self._docs[record.doc_id] = record
        _write_json_atomic(self._index_path, [asdict(d) for d in self._docs.values()])

    def get(self, doc_id: str) -> DocRecord | None:
        return self._docs.get(doc_id)

    def list(self) -> list[DocRecord]:
        return sorted(self._docs.values(), key=lambda d: d.created_at, reverse=True)

    def page_texts(self, doc_id: str) -> dict[int, str]:
        raw = json.loads((self.doc_dir(doc_id) / "pages.json").read_text(encoding="utf-8"))
        return {p["page_number"]: p["text"] for p in raw}

    def load_metrics(self, doc_id: str) -> list[dict] | None:
        """The cached snapshot rows, or None if the snapshot was never built."""
        path = self.doc_dir(doc_id) / "metrics.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None

    def save_metrics(self, doc_id: str, rows: list[dict]) -> None:
        _write_json_atomic(self.doc_dir(doc_id) / "metrics.json", rows)
