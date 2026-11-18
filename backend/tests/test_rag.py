import pytest

from tickmark.answer.llm import RawAnswer
from tickmark.answer.rag import INSUFFICIENT_MESSAGE, LLMOutputError, answer_question
from tickmark.ingest.chunking import Chunk
from tickmark.search.fusion import SearchHit


class FakeStore:
    def __init__(self, pages_and_text):
        self.hits = [SearchHit(Chunk(f"d:p{p}:c0", "d", p, t), 0.03, "both")
                     for p, t in pages_and_text]

    def hybrid_search(self, doc_id, query, k=6):
        return self.hits[:k]


class StubLLM:
    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def invoke(self, messages):
        self.calls.append(messages)
        return self.reply


STORE = FakeStore([(3, "Net profit for the year 26,713 crore."),
                   (30, "Revenue from operations 1,62,990 crore.")])


def test_answer_keeps_citations_that_were_retrieved():
    llm = StubLLM(RawAnswer(answer="Net profit was 26,713 crore.", pages=[3],
                            insufficient=False))
    a = answer_question(STORE, llm, "d", "What was net profit?")
    assert a.citations == [3]
    assert not a.insufficient
    assert a.answer == "Net profit was 26,713 crore."


def test_citation_to_a_page_not_retrieved_is_dropped():
    llm = StubLLM(RawAnswer(answer="Revenue was 1,62,990 crore.", pages=[30, 99],
                            insufficient=False))
    a = answer_question(STORE, llm, "d", "Revenue?")
    assert a.citations == [30]


def test_answer_with_only_invented_citations_becomes_insufficient():
    llm = StubLLM(RawAnswer(answer="Revenue was 5 crore.", pages=[99], insufficient=False))
    a = answer_question(STORE, llm, "d", "Revenue?")
    assert a.insufficient
    assert a.citations == []
    assert a.answer == INSUFFICIENT_MESSAGE


def test_model_refusal_has_no_citations():
    llm = StubLLM(RawAnswer(answer="Not in the context.", pages=[3], insufficient=True))
    a = answer_question(STORE, llm, "d", "Who won the World Cup?")
    assert a.insufficient
    assert a.citations == []
    assert a.answer == INSUFFICIENT_MESSAGE


def test_no_retrieved_chunks_refuses_without_calling_llm():
    llm = StubLLM(None)
    a = answer_question(FakeStore([]), llm, "d", "Anything?")
    assert a.insufficient
    assert llm.calls == []


def test_prompt_labels_context_with_pages():
    llm = StubLLM(RawAnswer(answer="x", pages=[3], insufficient=False))
    answer_question(STORE, llm, "d", "What was net profit?")
    prompt = "\n".join(m.content for m in llm.calls[0])
    assert "[page 3]" in prompt and "[page 30]" in prompt
    assert "What was net profit?" in prompt


def test_figures_not_on_cited_pages_are_flagged():
    llm = StubLLM(RawAnswer(answer="Net profit was 26,713 crore, up 1.8%.", pages=[3],
                            insufficient=False))
    pages = {3: "Net profit for the year 26,713 crore. 26,233 last year."}
    a = answer_question(STORE, llm, "d", "Net profit?", page_texts=pages)
    assert a.unverified == ["1.8"]


def test_unparseable_llm_output_fails_loudly():
    with pytest.raises(LLMOutputError):
        answer_question(STORE, StubLLM(None), "d", "Revenue?")
