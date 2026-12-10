"""How many of a page's numbers OCR gets right, measured against its text layer.

Renders pages that have a text layer as images, a clean stand-in for a scan,
reads them with OCR, and counts how many of the numbers in the text layer
appear in the OCR text. Numbers are what Tickmark cites, so this is the
error that matters. A real scan (skew, noise, low resolution) will do worse:
treat the result as an upper bound.

    uv run python scripts/ocr_check.py report.pdf 30 31 276 277
"""

import sys
import time
from pathlib import Path

import pdfplumber

from tickmark.answer.numcheck import find_numbers
from tickmark.ingest import ocr


def main(pdf_path: Path, page_numbers: list[int]) -> None:
    if not ocr.ocr_available():
        sys.exit("Tesseract is not installed.")
    total_found = total = 0
    with pdfplumber.open(pdf_path) as pdf:
        for n in page_numbers:
            page = pdf.pages[n - 1]
            truth = set(find_numbers(page.extract_text() or ""))
            start = time.perf_counter()
            image = page.to_image(resolution=ocr.OCR_DPI).original.convert("L")
            got = set(find_numbers(ocr.ocr_image(image)))
            secs = time.perf_counter() - start
            missed = sorted(truth - got)
            total_found += len(truth & got)
            total += len(truth)
            print(f"page {n}: {len(truth & got)}/{len(truth)} numbers, {secs:.1f} s"
                  + (f"; missed {missed[:8]}" if missed else ""))
    print(f"all pages: {total_found}/{total} numbers ({total_found / max(total, 1):.1%})")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), [int(p) for p in sys.argv[2:]])
