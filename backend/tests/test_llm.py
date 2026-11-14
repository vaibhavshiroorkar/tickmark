from pathlib import Path

from tickmark.answer.llm import RawAnswer, make_answer_llm
from tickmark.config import Settings


def _settings(models: tuple[str, ...]) -> Settings:
    return Settings(gemini_api_key="k", gemini_model=models[0], data_dir=Path("."),
                    embed_model="m", gemini_fallback_models=models[1:])


def test_answer_llm_falls_back_through_models_in_order():
    llm = make_answer_llm(_settings(("model-a", "model-b", "model-c")))
    chain = [llm.runnable, *llm.fallbacks]
    # Each step is chat_model.with_structured_output(...): first.bound is the chat model.
    assert [step.first.bound.model for step in chain] == ["model-a", "model-b", "model-c"]


def test_single_model_has_no_fallbacks():
    llm = make_answer_llm(_settings(("only",)))
    assert not hasattr(llm, "fallbacks")
    assert RawAnswer  # schema still importable from llm
