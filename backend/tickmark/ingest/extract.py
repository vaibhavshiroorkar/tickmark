"""Page-wise text extraction. Every piece of text keeps the page it came from."""

import argparse
import logging
import time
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


def _demo() -> None:
    parser = argparse.ArgumentParser(description="Extract a PDF page by page.")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--find", default="Revenue from operations",
                        help="show the first pages containing this text")
    args = parser.parse_args()

    start = time.perf_counter()
    pages = extract_pages(args.pdf)
    secs = time.perf_counter() - start

    empty = [p.page_number for p in pages if p.method == "empty"]
    chars = sum(len(p.text) for p in pages)
    print(f"{args.pdf.name}: {len(pages)} pages, {chars:,} chars, {secs:.1f}s")
    print(f"empty pages ({len(empty)}): {empty[:20]}{' ...' if len(empty) > 20 else ''}")

    hits = [p for p in pages if args.find.lower() in p.text.lower()]
    print(f"\npages containing {args.find!r}: {[p.page_number for p in hits][:15]}")
    for p in hits[:2]:
        i = p.text.lower().index(args.find.lower())
        print(f"\n--- page {p.page_number} ---\n{p.text[max(0, i - 100): i + 300]}")


if __name__ == "__main__":
    _demo()
