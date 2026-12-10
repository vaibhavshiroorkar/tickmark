import tomllib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tickmark.answer.llm import RawAnswer
from tickmark.answer.metrics import METRICS, MetricExtraction, MetricsExtraction
from tickmark.api import deps
from tickmark.api.app import app
from tickmark.ingest.registry import DocRegistry
from tickmark.search.store import VectorStore


class StubLLM:
    def __init__(self, reply=None, error=None):
        self.reply, self.error = reply, error

    def invoke(self, messages):
        if self.error:
            raise self.error
        return self.reply


class CountingMetricLLM:
    """Returns net profit from the fixture's page 3 for every metric; counts calls."""

    def __init__(self):
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        return MetricsExtraction(metrics=[MetricExtraction(
            name=METRICS[0].name, value="26,713", unit="₹ crore", period="fiscal 2025", page=3)])


@pytest.fixture
def make_client(tmp_path, embeddings):
    store = VectorStore(tmp_path / "chroma", "unused", embeddings=embeddings)
    registry = DocRegistry(tmp_path / "docs")
    metric_llm = CountingMetricLLM()

    def _make(llm=None, demo=False):
        app.dependency_overrides = {
            deps.get_store: lambda: store,
            deps.get_registry: lambda: registry,
            deps.get_llm: lambda: llm or StubLLM(
                RawAnswer(answer="Net profit was 26,713 crore.", pages=[3],
                          insufficient=False)),
            deps.get_metric_llm: lambda: metric_llm,
            deps.get_demo: lambda: demo,
        }
        return TestClient(app)

    yield _make
    app.dependency_overrides = {}


def _upload(client, path, name="sample.pdf"):
    with open(path, "rb") as f:
        return client.post("/api/documents", files={"file": (name, f, "application/pdf")})


def test_health(make_client):
    assert make_client().get("/api/health").json()["status"] == "ok"


def test_health_reports_the_package_version(make_client):
    # Regression: __init__.py hard-coded 0.1.0 while pyproject.toml said 1.1.0.
    pyproject = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml")
                              .read_text(encoding="utf-8"))
    assert make_client().get("/api/health").json()["version"] == pyproject["project"]["version"]


def test_upload_then_list(make_client, sample_pdf):
    client = make_client()
    r = _upload(client, sample_pdf)
    assert r.status_code == 200
    body = r.json()
    assert body["pages"] == 3 and body["filename"] == "sample.pdf"
    listed = client.get("/api/documents").json()
    assert [d["doc_id"] for d in listed] == [body["doc_id"]]


def test_scanned_upload_without_ocr_says_why(make_client, scan_only_pdf, monkeypatch):
    from tickmark.ingest import ocr
    monkeypatch.setattr(ocr, "ocr_available", lambda: False)
    r = _upload(make_client(), scan_only_pdf)
    assert r.status_code == 400
    assert "scanned" in r.json()["detail"]


def test_upload_rejects_non_pdf_bytes(make_client, tmp_path):
    fake = tmp_path / "fake.pdf"
    fake.write_bytes(b"hello, not a pdf")
    r = _upload(make_client(), fake)
    assert r.status_code == 400
    assert "PDF" in r.json()["detail"]


def test_upload_rejects_wrong_extension(make_client, sample_pdf):
    r = _upload(make_client(), sample_pdf, name="report.docx")
    assert r.status_code == 400


def test_ask_returns_answer_with_citations(make_client, sample_pdf):
    client = make_client()
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    r = client.post(f"/api/documents/{doc_id}/ask", json={"question": "Net profit?"})
    assert r.status_code == 200
    body = r.json()
    assert body["citations"] == [3]
    assert body["insufficient"] is False
    assert body["unverified"] == []  # 26,713 is printed on page 3 of the fixture
    assert all({"page", "text", "source"} <= s.keys() for s in body["sources"])


def test_ask_unknown_document_is_404(make_client):
    r = make_client().post("/api/documents/nope/ask", json={"question": "Revenue?"})
    assert r.status_code == 404


def test_blank_question_is_422(make_client, sample_pdf):
    client = make_client()
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    r = client.post(f"/api/documents/{doc_id}/ask", json={"question": "   "})
    assert r.status_code == 422


def test_gemini_quota_error_is_429(make_client, sample_pdf):
    # LangChain wraps the SDK error, keeping the original as __cause__.
    from google.genai.errors import ClientError
    from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError

    sdk = ClientError(429, {"error": {"message": "quota", "status": "RESOURCE_EXHAUSTED"}})
    err = ChatGoogleGenerativeAIError("Error calling model")
    err.__cause__ = sdk
    client = make_client(StubLLM(error=err))
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    r = client.post(f"/api/documents/{doc_id}/ask", json={"question": "Revenue?"})
    assert r.status_code == 429
    assert "quota" in r.json()["detail"].lower()


def test_metrics_are_extracted_once_then_cached(make_client, sample_pdf):
    client = make_client()
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    first = client.get(f"/api/documents/{doc_id}/metrics").json()
    assert len(first) == len(METRICS)
    assert first[0]["verified"] is True  # 26,713 is printed on page 3
    metric_llm = app.dependency_overrides[deps.get_metric_llm]()
    calls = metric_llm.calls
    assert client.get(f"/api/documents/{doc_id}/metrics").json() == first
    assert metric_llm.calls == calls  # served from cache


def test_metrics_csv_download(make_client, sample_pdf):
    client = make_client()
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    r = client.get(f"/api/documents/{doc_id}/metrics.csv")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert 'filename="sample-snapshot.csv"' in r.headers["content-disposition"]
    assert r.text.lstrip("﻿").startswith("metric,value,unit")


def test_source_pdf_is_served(make_client, sample_pdf):
    client = make_client()
    doc_id = _upload(client, sample_pdf).json()["doc_id"]
    r = client.get(f"/api/documents/{doc_id}/pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF-")


def test_demo_turns_uploads_off(make_client, sample_pdf):
    r = _upload(make_client(demo=True), sample_pdf)
    assert r.status_code == 403
    assert "demo" in r.json()["detail"]


def test_demo_serves_the_cached_snapshot_on_refresh(make_client, sample_pdf):
    doc_id = _upload(make_client(), sample_pdf).json()["doc_id"]
    client = make_client(demo=True)
    first = client.get(f"/api/documents/{doc_id}/metrics").json()
    metric_llm = app.dependency_overrides[deps.get_metric_llm]()
    calls = metric_llm.calls
    assert client.get(f"/api/documents/{doc_id}/metrics?refresh=true").json() == first
    assert metric_llm.calls == calls  # refresh ignored: no Gemini call


def test_health_says_whether_demo_is_on(make_client):
    assert make_client(demo=True).get("/api/health").json()["demo"] is True
    assert make_client().get("/api/health").json()["demo"] is False
