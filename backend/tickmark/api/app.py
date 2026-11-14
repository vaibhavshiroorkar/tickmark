"""REST API: upload a report, list reports, ask questions, fetch the source PDF.

Run: uv run uvicorn tickmark.api.app:app --reload
"""

import json
import logging
import shutil
import tempfile
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path, PurePath
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from google.genai.errors import APIError
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from pydantic import BaseModel, Field, field_validator

from tickmark import __version__
from tickmark.answer.llm import make_answer_llm, make_metric_llm
from tickmark.answer.metrics import Metric, extract_metrics, metrics_to_csv
from tickmark.answer.rag import LLMOutputError, answer_question
from tickmark.config import get_settings
from tickmark.ingest.extract import InvalidPDFError
from tickmark.ingest.pipeline import ingest_pdf
from tickmark.ingest.registry import DocRecord, DocRegistry
from tickmark.search.store import VectorStore

log = logging.getLogger(__name__)

MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # large annual reports are 5-30 MB

@asynccontextmanager
async def _lifespan(_: FastAPI):
    # Load the embedding model and build each document's BM25 index at startup.
    # Measured: the first question otherwise took 33 s instead of about 4 s.
    store, registry = get_store(), get_registry()
    for record in registry.list():
        store.hybrid_search(record.doc_id, "warm up", k=1)
    log.info("Warmed up %d document(s)", len(registry.list()))
    yield


app = FastAPI(title="Tickmark", version=__version__, lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite dev server
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# Dependencies. Built once per process; tests swap them via dependency_overrides.
@lru_cache
def get_store() -> VectorStore:
    s = get_settings()
    return VectorStore(s.chroma_dir, s.embed_model)


@lru_cache
def get_registry() -> DocRegistry:
    return DocRegistry(get_settings().docs_dir)


@lru_cache
def get_llm():
    return make_answer_llm(get_settings())


@lru_cache
def get_metric_llm():
    return make_metric_llm(get_settings())


StoreDep = Annotated[VectorStore, Depends(get_store)]
RegistryDep = Annotated[DocRegistry, Depends(get_registry)]
LLMDep = Annotated[Any, Depends(get_llm)]
MetricLLMDep = Annotated[Any, Depends(get_metric_llm)]


def _require_doc(registry: DocRegistry, doc_id: str) -> DocRecord:
    record = registry.get(doc_id)
    if record is None:
        raise HTTPException(404, f"No document with id {doc_id!r}")
    return record


# Gemini errors -> HTTP errors the UI can explain. LangChain wraps the SDK's
# APIError in ChatGoogleGenerativeAIError, so the status code is on __cause__.
@app.exception_handler(ChatGoogleGenerativeAIError)
@app.exception_handler(APIError)
def _gemini_error(_: Request, e: Exception) -> JSONResponse:
    sdk = e if isinstance(e, APIError) else e.__cause__
    code = sdk.code if isinstance(sdk, APIError) else None
    log.warning("Gemini API error %s: %s", code, e)
    if code == 429:
        return JSONResponse({"detail": "Gemini quota reached. The free tier allows 5 "
                                       "requests a minute: wait a minute and try again. "
                                       "If it persists, the daily quota is used up."}, 429)
    if code in (500, 503):
        return JSONResponse({"detail": "Gemini is overloaded. Try again shortly."}, 503)
    return JSONResponse({"detail": f"Gemini API error {code or 'unknown'}."}, 502)


@app.exception_handler(LLMOutputError)
def _bad_llm_output(_: Request, e: LLMOutputError) -> JSONResponse:
    log.warning("Unusable model output: %s", e)
    return JSONResponse({"detail": "The model returned an unusable answer. Try again."}, 502)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v.strip()


class Source(BaseModel):
    page: int
    text: str
    source: str  # "vector", "keyword" or "both"


class AskResponse(BaseModel):
    answer: str
    citations: list[int]
    insufficient: bool
    sources: list[Source]
    unverified: list[str]  # figures in the answer that no cited page prints


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.post("/api/documents")
def upload(file: UploadFile, store: StoreDep,
           registry: RegistryDep) -> DocRecord:
    # Plain `def`, not `async def`: ingesting takes up to ~80 s of CPU work, so
    # FastAPI runs it in a worker thread and the server stays responsive.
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


@app.get("/api/documents")
def list_documents(registry: RegistryDep) -> list[DocRecord]:
    return registry.list()


@app.get("/api/documents/{doc_id}/pdf")
def source_pdf(doc_id: str, registry: RegistryDep) -> FileResponse:
    record = _require_doc(registry, doc_id)
    return FileResponse(registry.doc_dir(doc_id) / "source.pdf",
                        media_type="application/pdf", filename=record.filename,
                        content_disposition_type="inline")


@app.post("/api/documents/{doc_id}/ask")
def ask(doc_id: str, body: AskRequest, store: StoreDep,
        registry: RegistryDep, llm: LLMDep) -> AskResponse:
    _require_doc(registry, doc_id)
    a = answer_question(store, llm, doc_id, body.question,
                        page_texts=registry.page_texts(doc_id))
    return AskResponse(
        answer=a.answer, citations=a.citations, insufficient=a.insufficient,
        sources=[Source(page=h.chunk.page_number, text=h.chunk.text, source=h.source)
                 for h in a.sources],
        unverified=a.unverified,
    )


def _metrics(doc_id: str, refresh: bool, store, registry: DocRegistry, llm) -> list[Metric]:
    """Cached in the document's folder: extraction costs five Gemini calls."""
    _require_doc(registry, doc_id)
    cache = registry.doc_dir(doc_id) / "metrics.json"
    if cache.exists() and not refresh:
        return [Metric.model_validate(m) for m in json.loads(cache.read_text(encoding="utf-8"))]
    metrics = extract_metrics(store, llm, doc_id, registry.page_texts(doc_id))
    cache.write_text(json.dumps([m.model_dump() for m in metrics], ensure_ascii=False,
                                indent=1), encoding="utf-8")
    return metrics


@app.get("/api/documents/{doc_id}/metrics")
def metrics(doc_id: str, store: StoreDep, registry: RegistryDep, llm: MetricLLMDep,
            refresh: bool = False) -> list[Metric]:
    return _metrics(doc_id, refresh, store, registry, llm)


@app.get("/api/documents/{doc_id}/metrics.csv")
def metrics_csv(doc_id: str, store: StoreDep, registry: RegistryDep,
                llm: MetricLLMDep) -> Response:
    record = _require_doc(registry, doc_id)
    body = metrics_to_csv(_metrics(doc_id, False, store, registry, llm))
    name = PurePath(record.filename).stem + "-snapshot.csv"
    # BOM so Excel opens the rupee sign correctly.
    return Response("﻿" + body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
