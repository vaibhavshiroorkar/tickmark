from tickmark.ingest.chunking import Chunk
from tickmark.search.fusion import rrf_merge
from tickmark.search.keyword import KeywordIndex, tokenize


def test_tokenize_keeps_indian_numbers_whole():
    tokens = tokenize("Revenue from operations 1,53,670 crore (2.5%)")
    assert "1,53,670" in tokens
    assert "revenue" in tokens
    assert "2.5" in tokens


def test_tokenize_adds_bigrams_for_phrases():
    tokens = tokenize("Revenue from operations")
    assert "revenue_from" in tokens
    assert "from_operations" in tokens


def _c(i: int, page: int, text: str) -> Chunk:
    return Chunk(f"d:p{page}:c{i}", "d", page, text)


def test_keyword_index_ranks_exact_phrase_first():
    chunks = [
        _c(0, 1, "Revenue recognition policy for operations of subsidiaries."),
        _c(0, 2, "Revenue from operations 1,62,990 crore for the year."),
        _c(0, 3, "Employee costs and other expenses."),
    ]
    hits = KeywordIndex(chunks).search("revenue from operations", k=3)
    assert hits[0].chunk.page_number == 2
    assert all(h.chunk.page_number != 3 for h in hits)  # zero-score chunks dropped


def test_term_in_half_of_a_tiny_corpus_still_matches():
    # Classic BM25 IDF is log(1) = 0 here, so the exact match scored nothing.
    chunks = [_c(0, 1, "Revenue 1,53,670 crore."), _c(0, 3, "Net profit 26,713 crore.")]
    hits = KeywordIndex(chunks).search("26,713")
    assert [h.chunk.page_number for h in hits] == [3]


def test_rrf_rewards_chunks_found_by_both():
    a, b, c = _c(0, 1, "a"), _c(0, 2, "b"), _c(0, 3, "c")
    fused = rrf_merge([[a, b], [c, b]], k=3)
    assert [ch.page_number for ch, _score in fused] == [2, 1, 3]


def test_hybrid_finds_exact_number(sample_pdf, tmp_path, embeddings):
    from tickmark.ingest.pipeline import ingest_pdf
    from tickmark.ingest.registry import DocRegistry
    from tickmark.search.store import VectorStore

    store = VectorStore(tmp_path / "chroma", "unused", embeddings=embeddings)
    rec = ingest_pdf(sample_pdf, "s.pdf", store, DocRegistry(tmp_path / "docs"))
    hits = store.hybrid_search(rec.doc_id, "26,713", k=2)
    assert hits[0].chunk.page_number == 3
    assert hits[0].source in {"keyword", "both"}
