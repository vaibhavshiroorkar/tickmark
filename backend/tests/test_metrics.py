import csv
import io

from tickmark.answer.metrics import (
    METRICS,
    MetricExtraction,
    MetricsExtraction,
    extract_metrics,
    metrics_to_csv,
)
from tickmark.ingest.chunking import Chunk
from tickmark.search.fusion import SearchHit

PAGES = {
    30: "Revenue from operations 1,36,592 1,28,933 5.9 1,62,990 1,53,670 6.1",
    277: "Profit attributable to owners of the Company 26,713 26,233",
}


class FakeStore:
    def __init__(self, pages=PAGES):
        self.pages = pages

    def hybrid_search(self, doc_id, query, k=6):
        return [SearchHit(Chunk(f"d:p{p}:c0", "d", p, t), 0.03, "both")
                for p, t in self.pages.items()]


class StubLLM:
    """Returns the given extractions in one reply, like the real single call."""

    def __init__(self, found: list[MetricExtraction]):
        self.found = found
        self.calls = 0
        self.prompt = ""

    def invoke(self, messages):
        self.calls += 1
        self.prompt = messages[-1].content
        return MetricsExtraction(metrics=self.found)


def _by_name(metrics):
    return {m.name: m for m in metrics}


def test_all_metrics_come_from_one_llm_call():
    # The Gemini free tier allows 5 requests a minute; five calls used it all.
    llm = StubLLM([])
    extract_metrics(FakeStore(), llm, "d", PAGES)
    assert llm.calls == 1
    assert all(spec.name in llm.prompt for spec in METRICS)


def test_value_printed_on_its_page_is_verified():
    llm = StubLLM([MetricExtraction(name="Revenue from operations", value="1,62,990",
                                    unit="₹ crore", period="fiscal 2025",
                                    basis="consolidated", page=30)])
    m = _by_name(extract_metrics(FakeStore(), llm, "d", PAGES))["Revenue from operations"]
    assert m.verified is True
    assert m.page == 30


def test_value_not_on_its_page_is_not_verified():
    llm = StubLLM([MetricExtraction(name="Net profit", value="26,713", page=30)])  # wrong page
    assert _by_name(extract_metrics(FakeStore(), llm, "d", PAGES))["Net profit"].verified is False


def test_page_that_was_not_retrieved_is_not_verified():
    llm = StubLLM([MetricExtraction(name="Net profit", value="26,713", page=999)])
    assert _by_name(extract_metrics(FakeStore(), llm, "d", PAGES))["Net profit"].verified is False


def test_unknown_names_from_the_model_are_ignored():
    llm = StubLLM([MetricExtraction(name="Market share", value="12", page=30)])
    names = [m.name for m in extract_metrics(FakeStore(), llm, "d", PAGES)]
    assert names == [spec.name for spec in METRICS]


def test_missing_metric_still_gets_a_row():
    rows = extract_metrics(FakeStore(), StubLLM([]), "d", PAGES)
    assert [m.name for m in rows] == [spec.name for spec in METRICS]
    assert all(m.value is None and m.verified is False for m in rows)


def test_empty_store_skips_the_llm():
    llm = StubLLM([])
    rows = extract_metrics(FakeStore(pages={}), llm, "d", {})
    assert llm.calls == 0
    assert all(m.value is None for m in rows)


def test_csv_has_header_and_one_row_per_metric():
    llm = StubLLM([MetricExtraction(name="Revenue from operations", value="1,62,990",
                                    unit="₹ crore", period="fiscal 2025", page=30)])
    text = metrics_to_csv(extract_metrics(FakeStore(), llm, "d", PAGES))
    rows = list(csv.DictReader(io.StringIO(text)))
    assert len(rows) == len(METRICS)
    assert rows[0]["metric"] == "Revenue from operations"
    assert rows[0]["value"] == "1,62,990" and rows[0]["verified"] == "yes"
