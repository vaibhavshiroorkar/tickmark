"""Check that every figure in a generated answer is printed on a cited page.

The LLM can copy a figure from the wrong row, mix up FY25 and FY24, or work
out a growth rate itself. None of those are on the page it cites, so they are
flagged for the analyst instead of being shown as fact.
"""

import re
from decimal import Decimal, InvalidOperation

# A number with optional thousands groups (Indian 1,53,670 or Western 153,670),
# optional decimals, and optional accounting parentheses for negatives.
_NUMBER = re.compile(r"\(?\d+(?:,\d+)*(?:\.\d+)?\)?")
_YEAR = re.compile(r"(19|20)\d\d")


def normalize_number(raw: str) -> str | None:
    """'1,53,670' -> '153670', '(1,234.5)' -> '-1234.5', '22.00' -> '22'."""
    s = raw.strip()
    negative = s.startswith("(") and s.endswith(")")
    s = s.strip("()").replace(",", "")
    try:
        value = Decimal(s)
    except InvalidOperation:
        return None
    if negative:
        value = -value
    return format(value.normalize(), "f").removesuffix(".0")


def find_numbers(text: str) -> list[str]:
    """Numbers as written, without surrounding brackets that are not a negative."""
    found = []
    for m in _NUMBER.finditer(text):
        tok = m.group(0)
        if tok.count("(") != tok.count(")"):  # "(see 26,713" -> drop the stray bracket
            tok = tok.strip("()")
        found.append(tok)
    return found


def _magnitude(raw: str) -> str | None:
    n = normalize_number(raw)
    return n.lstrip("-") if n is not None else None


def unverified_numbers(text: str, page_texts: dict[int, str],
                       cited_pages: list[int]) -> list[str]:
    """Figures in `text` that appear on none of the cited pages.

    Matching ignores sign: reports print a fall as (35.5) while answers say
    "fell 35.5%". Years and the cited page numbers themselves are skipped.
    """
    on_pages: set[str] = set()
    for p in cited_pages:
        on_pages.update(filter(None, map(_magnitude, find_numbers(page_texts.get(p, "")))))

    skip = {str(p) for p in cited_pages}
    flagged: list[str] = []
    for raw in find_numbers(text):
        bare = raw.strip("()")
        if bare in skip or _YEAR.fullmatch(bare):
            continue
        if _magnitude(raw) not in on_pages and raw not in flagged:
            flagged.append(raw)
    return flagged


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Check a sample answer against a mock report page.")
    parser.add_argument("answer", nargs="?", help="Try your own sentence about revenue.")
    args = parser.parse_args()

    pages = {30: "Revenue from operations (INR crore) 1,62,990"}
    print("Sample page 30:", pages[30])
    answers = [args.answer] if args.answer is not None else [
        "Revenue was INR 162,990 crore.",
        "Revenue was INR 162,900 crore.",
    ]
    for answer in answers:
        print("Answer:", answer)
        missing = unverified_numbers(answer, pages, [30])
        print("Missing from page 30:", ", ".join(missing) or "none")
