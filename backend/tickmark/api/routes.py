"""The endpoints: upload, list, ask, snapshot, CSV and the source PDF."""

import shutil
import tempfile
from pathlib import Path, PurePath

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from tickmark import __version__
from tickmark.answer.metrics import Metric, extract_metrics, metrics_to_csv
from tickmark.answer.rag import answer_question
from tickmark.api.deps import (
    DemoDep,
    LLMDep,
    MetricLLMDep,
    RegistryDep,
    StoreDep,
    require_doc,
)
from tickmark.api.schemas import AskRequest, AskResponse, Health, Source
from tickmark.ingest.extract import InvalidPDFError
from tickmark.ingest.pipeline import ingest_pdf
from tickmark.ingest.registry import DocRecord, DocRegistry

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # large annual reports are 5-30 MB
DEMO_UPLOADS_OFF = ("Uploads are turned off in this public demo. Run Tickmark on your own "
                    "machine to try other reports.")

router = APIRouter(prefix="/api")


@router.get("/health")
def health(demo: DemoDep) -> Health:
    return Health(status="ok", version=__version__, demo=demo)


@router.post("/documents")
def upload(file: UploadFile, store: StoreDep, registry: RegistryDep,
           demo: DemoDep) -> DocRecord:
    # Plain `def`, not `async def`: ingesting takes up to ~80 s of CPU work, so
    # FastAPI runs it in a worker thread and the server stays responsive.
    if demo:
        raise HTTPException(403, DEMO_UPLOADS_OFF)
    filename = PurePath(file.filename or "upload.pdf").name  # drop any client path
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "upload.pdf"
        with open(path, "wb") as out:
            shutil.copyfileobj(file.file, out, length=1 << 20)
        size = path.stat().st_size
        if size > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"File is {size / 2**20:.0f} MB; the limit is "
                                     f"{MAX_UPLOAD_BYTES // 2**20} MB.")
        with open(path, "rb") as f:
            if f.read(5) != b"%PDF-":
                raise HTTPException(400, "That file is not a PDF.")
        try:
            return ingest_pdf(path, filename, store, registry)
        except InvalidPDFError as e:
            raise HTTPException(400, f"Could not read the PDF: {e}") from e


@router.get("/documents")
def list_documents(registry: RegistryDep) -> list[DocRecord]:
    return registry.list()


@router.get("/documents/{doc_id}/pdf")
def source_pdf(doc_id: str, registry: RegistryDep) -> FileResponse:
    record = require_doc(registry, doc_id)
    return FileResponse(registry.doc_dir(doc_id) / "source.pdf",
                        media_type="application/pdf", filename=record.filename,
                        content_disposition_type="inline")


@router.post("/documents/{doc_id}/ask")
def ask(doc_id: str, body: AskRequest, store: StoreDep,
        registry: RegistryDep, llm: LLMDep) -> AskResponse:
    require_doc(registry, doc_id)
    a = answer_question(store, llm, doc_id, body.question,
                        page_texts=registry.page_texts(doc_id))
    return AskResponse(
        answer=a.answer, citations=a.citations, insufficient=a.insufficient,
        sources=[Source(page=h.chunk.page_number, text=h.chunk.text, source=h.source)
                 for h in a.sources],
        unverified=a.unverified,
    )


def _snapshot(doc_id: str, refresh: bool, store, registry: DocRegistry, llm) -> list[Metric]:
    """Cached per report: building it costs a Gemini call."""
    require_doc(registry, doc_id)
    cached = registry.load_metrics(doc_id)
    if cached is not None and not refresh:
        return [Metric.model_validate(m) for m in cached]
    metrics = extract_metrics(store, llm, doc_id, registry.page_texts(doc_id))
    registry.save_metrics(doc_id, [m.model_dump() for m in metrics])
    return metrics


@router.get("/documents/{doc_id}/metrics")
def metrics(doc_id: str, store: StoreDep, registry: RegistryDep, llm: MetricLLMDep,
            demo: DemoDep, refresh: bool = False) -> list[Metric]:
    # The demo keeps its cached snapshot: re-extracting spends the shared quota.
    return _snapshot(doc_id, refresh and not demo, store, registry, llm)


@router.get("/documents/{doc_id}/metrics.csv")
def metrics_csv(doc_id: str, store: StoreDep, registry: RegistryDep,
                llm: MetricLLMDep) -> Response:
    record = require_doc(registry, doc_id)
    body = metrics_to_csv(_snapshot(doc_id, False, store, registry, llm))
    name = PurePath(record.filename).stem + "-snapshot.csv"
    # BOM so Excel opens the rupee sign correctly.
    return Response("﻿" + body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
