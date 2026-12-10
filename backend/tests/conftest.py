from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# Text on each page of the fixture report. An empty string is a blank page,
# which stands in for a scanned page with no text layer.
SAMPLE_PAGES = [
    "Consolidated Statement of Profit and Loss. Revenue from operations 1,53,670 crore.",
    "",
    "Net profit for the year 26,713 crore. Basic EPS 64.50.",
]


def write_pdf(path: Path, pages: list[str]) -> Path:
    c = canvas.Canvas(str(path), pagesize=A4)
    for text in pages:
        if text:
            c.drawString(72, 750, text)
        c.showPage()
    c.save()
    return path


@pytest.fixture
def sample_pdf(tmp_path) -> Path:
    return write_pdf(tmp_path / "sample.pdf", SAMPLE_PAGES)


SCANNED_TEXT = "Revenue from operations 1,53,670 crore"


def write_mixed_pdf(path: Path, pages: list[tuple[str, str]], speckle: bool = False) -> Path:
    """Each page is ("scan", text), drawn as a picture of the text with no
    text layer, like a scanner makes, or ("text", text), a normal text page.
    speckle sprinkles grey dots over scans, like a dusty scanner glass."""
    import random

    from PIL import Image, ImageDraw, ImageFont
    from reportlab.lib.utils import ImageReader

    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    rng = random.Random(7)
    for kind, text in pages:
        if kind == "scan":
            img = Image.new("L", (2400, 300), 255)
            ImageDraw.Draw(img).text((40, 100), text, fill=0,
                                     font=ImageFont.load_default(size=72))
            if speckle:
                px = img.load()
                for _ in range(img.width * img.height // 30):
                    px[rng.randrange(img.width), rng.randrange(img.height)] = rng.choice((60, 120))
            c.drawImage(ImageReader(img), 36, height - 160, width=width - 72, height=72)
        else:
            c.drawString(72, 750, text)
        c.showPage()
    c.save()
    return path


@pytest.fixture
def scanned_pdf(tmp_path) -> Path:
    """Page 1 is a scan, page 2 has a text layer."""
    return write_mixed_pdf(tmp_path / "scanned.pdf",
                           [("scan", SCANNED_TEXT), ("text", "Net profit 26,713 crore.")])


@pytest.fixture
def speckled_scan_pdf(tmp_path) -> Path:
    return write_mixed_pdf(tmp_path / "speckled.pdf", [("scan", SCANNED_TEXT)], speckle=True)


@pytest.fixture
def scan_only_pdf(tmp_path) -> Path:
    return write_mixed_pdf(tmp_path / "scan-only.pdf", [("scan", SCANNED_TEXT)])


@pytest.fixture(scope="session")
def embeddings():
    # Loading the model is the slow part, so the whole test session shares one.
    from tickmark.config import DEFAULT_EMBED_MODEL
    from tickmark.search.embeddings import FastEmbedEmbeddings

    return FastEmbedEmbeddings(DEFAULT_EMBED_MODEL)
