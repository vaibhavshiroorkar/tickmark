import logging

import pytest

from tickmark.ingest import ocr
from tickmark.ingest.extract import ScannedPDFError, extract_pages

requires_tesseract = pytest.mark.skipif(
    not ocr.ocr_available(), reason="Tesseract is not installed (CI and the Docker image have it)")


@pytest.fixture
def no_tesseract(monkeypatch):
    monkeypatch.setattr(ocr, "ocr_available", lambda: False)


@pytest.fixture
def ocr_forbidden(monkeypatch):
    def fail(image):
        raise AssertionError("OCR ran on a page that has a text layer or no image")
    monkeypatch.setattr(ocr, "ocr_image", fail)


@requires_tesseract
def test_scanned_page_is_read_with_ocr(scanned_pdf):
    scan, text = extract_pages(scanned_pdf)
    assert scan.method == "ocr"
    assert "1,53,670" in scan.text
    assert "Revenue" in scan.text
    assert text.method == "text"


@requires_tesseract
def test_speckled_scan_is_cleaned_before_ocr(speckled_scan_pdf):
    # Raw Tesseract output on speckled pages lost most numbers (21% kept on
    # five Infosys pages); a median filter brought that back to 90%.
    (page,) = extract_pages(speckled_scan_pdf)
    assert "1,53,670" in page.text


def test_text_and_blank_pages_skip_ocr(sample_pdf, ocr_forbidden):
    # sample_pdf has a blank page with no image: nothing there to read.
    pages = extract_pages(sample_pdf)
    assert [p.method for p in pages] == ["text", "empty", "text"]


def test_fully_scanned_pdf_without_tesseract_fails_clearly(scan_only_pdf, no_tesseract):
    with pytest.raises(ScannedPDFError, match="scanned"):
        extract_pages(scan_only_pdf)


def test_partly_scanned_pdf_without_tesseract_keeps_text_and_warns(
        scanned_pdf, no_tesseract, caplog):
    with caplog.at_level(logging.WARNING):
        scan, text = extract_pages(scanned_pdf)
    assert scan.method == "empty" and scan.text == ""
    assert text.method == "text"
    assert "1 scanned page" in caplog.text
