"""Split pages into overlapping chunks. A chunk never crosses a page boundary,
so every chunk can cite exactly one page."""

import re
from dataclasses import dataclass

from tickmark.ingest.extract import Page

_WORD = re.compile(r"\S+")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str  # "<doc_id>:p<page>:c<i>", readable in logs and Chroma
    doc_id: str
    page_number: int
    text: str


def _split_text(text: str, size: int, overlap: int) -> list[str]:
    """Windows of at most `size` chars, cut only between words.

    Slices the original string (not re-joined words), so newlines survive.
    Table rows in annual reports are separated only by newlines.
    """
    spans = [m.span() for m in _WORD.finditer(text)]
    pieces: list[str] = []
    i = 0
    while i < len(spans):
        start = spans[i][0]
        j = i
        while j + 1 < len(spans) and spans[j + 1][1] - start <= size:
            j += 1
        end = spans[j][1]  # a single word longer than `size` becomes its own chunk
        pieces.append(text[start:end])
        if j + 1 >= len(spans):
            break
        # Next window starts at the first word inside the last `overlap` chars,
        # but always moves forward so the loop ends.
        k = i + 1
        while k <= j and spans[k][0] < end - overlap:
            k += 1
        i = k
    return pieces


def chunk_pages(doc_id: str, pages: list[Page], size: int = 1000,
                overlap: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        for i, piece in enumerate(_split_text(page.text, size, overlap)):
            chunks.append(Chunk(f"{doc_id}:p{page.page_number}:c{i}", doc_id,
                                page.page_number, piece))
    return chunks
