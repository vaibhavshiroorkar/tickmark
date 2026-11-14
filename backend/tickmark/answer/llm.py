"""Gemini models, wrapped by LangChain to return validated structured output.

Every call goes to the first model, then falls back through the others on
any error. Verified on 2026-12-10: the free tier allows 20 requests a day per
model on gemini-3.5-flash, and several models returned 503 "high demand" for
long stretches. One model alone made the app go dark.
"""

from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from tickmark.config import Settings


class RawAnswer(BaseModel):
    """What the model must return. Pydantic rejects anything else."""

    answer: str = Field(description="The answer, using only the context. Keep figures "
                                    "exactly as written, with their units and period.")
    pages: list[int] = Field(description="Page numbers of the context blocks the answer "
                                         "uses. Empty if insufficient.")
    insufficient: bool = Field(description="True if the context does not contain the "
                                           "answer.")


def make_chat_model(settings: Settings, model: str) -> ChatGoogleGenerativeAI:
    # Temperature left at the model default: Google advises against lowering it
    # for Gemini 3-series models (assumed to hold for 3.5; see DECISIONS.md).
    return ChatGoogleGenerativeAI(
        model=model,
        google_api_key=settings.gemini_api_key,
        max_retries=1,  # one retry, then the next model: faster than waiting out a 503
        timeout=60,
    )


def _structured_with_fallbacks(settings: Settings, schema: type[BaseModel]) -> Runnable:
    models = [settings.gemini_model, *settings.gemini_fallback_models]
    chain = [make_chat_model(settings, m).with_structured_output(schema) for m in models]
    return chain[0].with_fallbacks(chain[1:]) if len(chain) > 1 else chain[0]


def make_answer_llm(settings: Settings) -> Runnable:
    """A runnable whose .invoke(messages) returns a RawAnswer (or None if unparseable)."""
    return _structured_with_fallbacks(settings, RawAnswer)


def make_metric_llm(settings: Settings) -> Runnable:
    """A runnable whose .invoke(messages) returns a MetricsExtraction (or None)."""
    from tickmark.answer.metrics import (
        MetricsExtraction,  # metrics imports nothing from here
    )

    return _structured_with_fallbacks(settings, MetricsExtraction)
