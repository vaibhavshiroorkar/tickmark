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


@pytest.fixture(scope="session")
def embeddings():
    # Loading the model is the slow part, so the whole test session shares one.
    from langchain_huggingface import HuggingFaceEmbeddings

    from tickmark.config import DEFAULT_EMBED_MODEL
    return HuggingFaceEmbeddings(model_name=DEFAULT_EMBED_MODEL,
                                 encode_kwargs={"normalize_embeddings": True})
