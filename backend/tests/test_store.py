import pytest
from langchain_huggingface import HuggingFaceEmbeddings

from findoc.config import DEFAULT_EMBED_MODEL
from findoc.extract import InvalidPDFError
from findoc.ingest import ingest_pdf
from findoc.registry import DocRegistry
from findoc.store import VectorStore


@pytest.fixture(scope="session")
def embeddings():
    # Loading the model is the slow part, so the whole test session shares one.
    return HuggingFaceEmbeddings(model_name=DEFAULT_EMBED_MODEL,
                                 encode_kwargs={"normalize_embeddings": True})


@pytest.fixture
def store(tmp_path, embeddings):
    return VectorStore(tmp_path / "chroma", DEFAULT_EMBED_MODEL, embeddings=embeddings)


@pytest.fixture
def registry(tmp_path):
    return DocRegistry(tmp_path / "docs")


def test_search_finds_the_right_page(sample_pdf, store, registry):
    rec = ingest_pdf(sample_pdf, "sample.pdf", store, registry)
    hits = store.search(rec.doc_id, "net profit for the year")
    assert hits[0].chunk.page_number == 3
    assert hits[0].chunk.doc_id == rec.doc_id
    assert 0 < hits[0].score <= 1


def test_search_is_filtered_to_one_document(sample_pdf, store, registry):
    ingest_pdf(sample_pdf, "sample.pdf", store, registry)
    assert store.search("some-other-doc", "net profit") == []


def test_reingesting_same_file_is_idempotent(sample_pdf, store, registry):
    a = ingest_pdf(sample_pdf, "sample.pdf", store, registry)
    b = ingest_pdf(sample_pdf, "renamed.pdf", store, registry)
    assert a.doc_id == b.doc_id
    assert len(registry.list()) == 1
    assert len(store.search(a.doc_id, "revenue", k=10)) == a.chunks


def test_registry_keeps_full_page_text(sample_pdf, store, registry):
    rec = ingest_pdf(sample_pdf, "sample.pdf", store, registry)
    texts = registry.page_texts(rec.doc_id)
    assert set(texts) == {1, 2, 3}
    assert texts[2] == ""
    assert "26,713" in texts[3]
    assert rec.pages == 3


def test_registry_survives_reload(sample_pdf, store, registry, tmp_path):
    rec = ingest_pdf(sample_pdf, "sample.pdf", store, registry)
    again = DocRegistry(tmp_path / "docs")
    assert again.get(rec.doc_id) == rec


def test_invalid_pdf_registers_nothing(tmp_path, store, registry):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    with pytest.raises(InvalidPDFError):
        ingest_pdf(bad, "bad.pdf", store, registry)
    assert registry.list() == []
