"""Page-wise text extraction. Every piece of text keeps the page it came from.

Pages with a text layer are read directly. Scanned pages (no text, but an
image) are read with OCR when Tesseract is installed.
"""

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError
from pdfplumber.utils.exceptions import PdfminerException

from tickmark.ingest import ocr

log = logging.getLogger(__name__)


class InvalidPDFError(ValueError):
    """The file is not a readable PDF."""


class ScannedPDFError(InvalidPDFError):
    """Every page is scanned and this server cannot run OCR."""


@dataclass(frozen=True)
class Page:
    page_number: int  # 1-based, matches the page counter in a PDF viewer
    text: str
    method: str  # "text" (native text layer), "ocr", or "empty"


def extract_pages(pdf_path: Path) -> list[Page]:
    """Return one Page per PDF page, in order, including empty ones.

    Empty pages are kept rather than dropped, so page numbers never shift.
    """
    try:
        pdf = pdfplumber.open(pdf_path)
    except (PdfminerException, PDFSyntaxError) as e:
        raise InvalidPDFError(f"{Path(pdf_path).name} is not a readable PDF: {e}") from e

    with pdf:
        texts: list[str] = []
        scanned: list[int] = []  # 0-based indexes of pages that need OCR
        for i, page in enumerate(pdf.pages):
            text = (page.extract_text() or "").strip()
            texts.append(text)
            # A blank page has no image: there is nothing to read on it.
            if not text and page.images:
                scanned.append(i)
            page.close()  # frees the page's parsed objects; big reports otherwise use GBs

        ocr_texts = _ocr_pages(pdf, scanned, Path(pdf_path).name, len(texts))

    pages = []
    for i, text in enumerate(texts):
        if ocr_text := ocr_texts.get(i):
            pages.append(Page(i + 1, ocr_text, "ocr"))
        else:
            pages.append(Page(i + 1, text, "text" if text else "empty"))
    return pages


def _ocr_pages(pdf, indexes: list[int], name: str, total: int) -> dict[int, str]:
    if not indexes:
        return {}
    if not ocr.ocr_available():
        if len(indexes) == total:
            raise ScannedPDFError(
                f"{name} is a scanned PDF with no text layer, and OCR (Tesseract) is not "
                "installed on this server.")
        log.warning("%s: %d scanned page%s left empty: Tesseract is not installed",
                    name, len(indexes), "" if len(indexes) == 1 else "s")
        return {}

    start = time.perf_counter()
    workers = os.cpu_count() or 2
    results: dict[int, str] = {}
    # Pages are rendered one at a time on this thread (pdfium is not thread
    # safe) and OCR runs in a pool: each call is a separate tesseract process.
    # Batches keep only a few rendered pages in memory at once.
    with ThreadPoolExecutor(workers) as pool:
        for b in range(0, len(indexes), workers):
            batch = indexes[b:b + workers]
            images = [pdf.pages[i].to_image(resolution=ocr.OCR_DPI).original.convert("L")
                      for i in batch]
            for i, text in zip(batch, pool.map(ocr.ocr_image, images), strict=True):
                results[i] = text
    log.info("%s: OCR read %d page%s in %.1f s", name, len(indexes),
             "" if len(indexes) == 1 else "s", time.perf_counter() - start)
    return results
