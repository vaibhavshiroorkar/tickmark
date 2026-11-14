import pytest

from tickmark.ingest.extract import InvalidPDFError, extract_pages


def test_one_page_object_per_pdf_page(sample_pdf):
    pages = extract_pages(sample_pdf)
    assert [p.page_number for p in pages] == [1, 2, 3]


def test_page_text_keeps_indian_number_format(sample_pdf):
    pages = extract_pages(sample_pdf)
    assert "1,53,670" in pages[0].text
    assert pages[0].method == "text"


def test_blank_page_is_kept_and_marked_empty(sample_pdf):
    blank = extract_pages(sample_pdf)[1]
    assert blank.text == ""
    assert blank.method == "empty"


def test_non_pdf_raises_invalid_pdf(tmp_path):
    bad = tmp_path / "notes.pdf"
    bad.write_bytes(b"hello, this is not a pdf")
    with pytest.raises(InvalidPDFError):
        extract_pages(bad)
