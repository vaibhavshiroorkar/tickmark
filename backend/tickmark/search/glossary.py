"""Expand analyst wording into the wording annual reports actually use.

Measured on Infosys AR 2024-25: "net profit" never appears next to the figure.
The statement says "Profit attributable to owners of the Company 26,713", so
the answer chunk ranked 7th and the model (correctly) refused. Appending the
report's terms to the query fixes the vocabulary gap for both search methods.
"""

import re

# Analyst term (regex, whole words) -> terms used in Indian annual reports (Ind AS).
GLOSSARY: list[tuple[str, list[str]]] = [
    (r"net profit|net income|pat|bottom line",
     ["profit for the year", "profit attributable to owners of the company"]),
    (r"revenue|sales|turnover|top line", ["revenue from operations"]),
    (r"ebitda|operating profit|ebit",
     ["operating profit", "operating margin", "depreciation and amortisation"]),
    (r"eps", ["earnings per share", "earnings per equity share"]),
    (r"borrowings|debt|leverage|loans",
     ["borrowings", "debt-free", "lease liabilities"]),
    (r"dividend|payout", ["dividend per share", "payout ratio"]),
]
_COMPILED = [(re.compile(rf"\b(?:{pat})\b", re.IGNORECASE), extra) for pat, extra in GLOSSARY]


def expand_query(query: str) -> str:
    extra: list[str] = []
    for pattern, terms in _COMPILED:
        if pattern.search(query):
            extra += [t for t in terms if t not in extra]
    return f"{query} ({'; '.join(extra)})" if extra else query
