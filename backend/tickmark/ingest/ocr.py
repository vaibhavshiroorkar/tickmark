"""OCR for scanned pages, with Tesseract.

Tesseract is a system program, not a Python package: `apt install
tesseract-ocr` in the Docker image and CI, the UB Mannheim installer on
Windows. pytesseract only calls it.
"""

import functools

import pytesseract
from PIL import ImageFilter, ImageOps

# Pages are rendered at this resolution before OCR. Tesseract reads printed
# text best at about 300 dpi; lower loses the small print in financial tables.
OCR_DPI = 300


@functools.cache
def _tesseract_found() -> bool:
    try:
        pytesseract.get_tesseract_version()
    except pytesseract.TesseractNotFoundError:
        return False
    return True


def ocr_available() -> bool:
    return _tesseract_found()


def clean_scan(image):
    """Removes scanner speckle and stretches contrast, on a greyscale image.

    Measured on five Infosys pages turned into fake scans (scripts/ocr_check.py
    measures the clean case): with speckle, raw OCR kept 21% of the numbers
    and this kept 90%; without speckle it cost one point (96% -> 95%).
    Hard black-and-white thresholding scored 80% on both, so it is not used.
    """
    return ImageOps.autocontrast(image.filter(ImageFilter.MedianFilter(3)))


def ocr_image(image) -> str:
    """Text of one greyscale page image. psm 3 lets Tesseract find columns
    and blocks itself, which suits report pages that mix prose and tables."""
    return pytesseract.image_to_string(clean_scan(image), lang="eng",
                                       config="--psm 3").strip()
