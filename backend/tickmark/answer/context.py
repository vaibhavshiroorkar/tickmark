"""The context block both prompts send to the model."""

from tickmark.search.fusion import SearchHit


def format_context(hits: list[SearchHit]) -> str:
    """Passages labelled "[page N]", the label the prompts tell the model to cite."""
    return "\n\n".join(f"[page {h.chunk.page_number}]\n{h.chunk.text}" for h in hits)
