"""Page-wise text extraction. Every piece of text keeps the page it came from."""

import logging
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError
from pdfplumber.utils.exceptions import PdfminerException

log = logging.getLogger(__name__)


class InvalidPDFError(ValueError):
    """The file is not a readable PDF."""


@dataclass(frozen=True)
class Page:
    page_number: int  # 1-based, matches the page counter in a PDF viewer
    text: str
    method: str  # "text" (native text layer), "ocr", or "empty"


def extract_pages(pdf_path: Path) -> list[Page]:
    """Return one Page per PDF page, in order, including empty ones.

    Empty pages are kept rather than dropped, so page numbers never shift and
    a later OCR pass knows which pages need it.
    """
    try:
        pdf = pdfplumber.open(pdf_path)
    except (PdfminerException, PDFSyntaxError) as e:
        raise InvalidPDFError(f"{Path(pdf_path).name} is not a readable PDF: {e}") from e

    pages: list[Page] = []
    with pdf:
        for i, page in enumerate(pdf.pages, start=1):
            text = (page.extract_text() or "").strip()
            pages.append(Page(page_number=i, text=text, method="text" if text else "empty"))
            page.close()  # frees the page's parsed objects; big reports otherwise use GBs
    return pages
