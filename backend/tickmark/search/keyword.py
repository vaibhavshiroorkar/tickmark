"""BM25 keyword search over one document's chunks.

Vector search matches meaning; it is weak on exact phrases and numbers, which
annual-report questions are full of ("Revenue from operations", "26,713").
BM25 scores exact token matches, so the two complement each other.
"""

import math
import re
from itertools import pairwise

from rank_bm25 import BM25Okapi

from tickmark.ingest.chunking import Chunk


class _LuceneBM25(BM25Okapi):
    """BM25 with Lucene's IDF, log(1 + (N - df + 0.5) / (df + 0.5)).

    Classic Okapi IDF is zero when a term is in exactly half the chunks and
    negative above that, so in a short document an exact match could score
    nothing. Lucene's form is always positive.
    """

    def _calc_idf(self, nd):
        n = self.corpus_size
        self.idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in nd.items()}

# Numbers stay whole with Indian/Western grouping and decimals: 1,53,670 / 64.50.
_TOKEN = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?|[a-z]+")


def tokenize(text: str) -> list[str]:
    """Lowercase words and numbers, plus bigrams so phrases score higher.

    No stopword removal: "from" is what makes "revenue_from" a useful bigram,
    and BM25's IDF already gives common words little weight.
    """
    words = _TOKEN.findall(text.lower())
    return words + [f"{a}_{b}" for a, b in pairwise(words)]


class KeywordIndex:
    def __init__(self, chunks: list[Chunk]):
        self._chunks = chunks
        self._bm25 = _LuceneBM25([tokenize(c.text) for c in chunks]) if chunks else None

    def search(self, query: str, k: int = 20):
        from tickmark.search.store import (
            SearchHit,  # avoid a circular import at load time
        )

        if self._bm25 is None:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [SearchHit(self._chunks[i], round(float(scores[i]), 4), "keyword")
                for i in ranked[:k] if scores[i] > 0]
