from tickmark.ingest.chunking import chunk_pages
from tickmark.ingest.extract import Page


def _words(n: int, prefix: str = "w") -> str:
    # 5-char tokens ("w0001") + space -> 6 chars per word
    return " ".join(f"{prefix}{i:04d}" for i in range(n))


def test_long_page_splits_into_chunks_that_keep_page_number():
    page = Page(page_number=7, text=_words(420), method="text")  # ~2520 chars
    chunks = chunk_pages("doc1", [page], size=1000, overlap=150)
    assert len(chunks) == 3
    assert all(c.page_number == 7 for c in chunks)
    assert all(len(c.text) <= 1000 for c in chunks)


def test_consecutive_chunks_overlap():
    page = Page(page_number=1, text=_words(420), method="text")
    a, b, *_ = chunk_pages("doc1", [page], size=1000, overlap=150)
    tail = a.text[-150:].split(" ", 1)[1]  # drop a possibly partial first word
    assert b.text.startswith(tail.split(" ")[0])
    assert tail in b.text


def test_words_are_never_cut():
    page = Page(page_number=1, text=_words(420), method="text")
    for c in chunk_pages("doc1", [page], size=1000, overlap=150):
        assert all(len(w) == 5 for w in c.text.split(" "))


def test_chunks_never_cross_pages():
    pages = [Page(1, _words(10, "a"), "text"), Page(2, _words(10, "b"), "text")]
    chunks = chunk_pages("doc1", pages)
    assert [c.page_number for c in chunks] == [1, 2]
    assert "b0000" not in chunks[0].text


def test_empty_pages_give_no_chunks():
    pages = [Page(1, "", "empty"), Page(2, "some text", "text")]
    chunks = chunk_pages("doc1", pages)
    assert [c.page_number for c in chunks] == [2]


def test_chunk_ids_are_unique_and_readable():
    pages = [Page(1, _words(420), "text"), Page(2, _words(10), "text")]
    ids = [c.chunk_id for c in chunk_pages("doc1", pages)]
    assert len(ids) == len(set(ids))
    assert ids[0] == "doc1:p1:c0"
    assert ids[-1] == "doc1:p2:c0"
