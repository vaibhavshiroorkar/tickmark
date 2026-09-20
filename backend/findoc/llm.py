"""The Gemini model, wrapped by LangChain to return validated structured output."""

from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field

from findoc.config import Settings


class RawAnswer(BaseModel):
    """What the model must return. Pydantic rejects anything else."""

    answer: str = Field(description="The answer, using only the context. Keep figures "
                                    "exactly as written, with their units and period.")
    pages: list[int] = Field(description="Page numbers of the context blocks the answer "
                                         "uses. Empty if insufficient.")
    insufficient: bool = Field(description="True if the context does not contain the "
                                           "answer.")


def make_chat_model(settings: Settings) -> ChatGoogleGenerativeAI:
    # Temperature left at the model default: Google advises against lowering it
    # for Gemini 3-series models (assumed to hold for 3.5; see DECISIONS.md).
    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.gemini_api_key,
        max_retries=3,  # retries 429/503 with backoff; 503 "overloaded" was seen in setup
        timeout=60,
    )


def make_answer_llm(settings: Settings) -> Runnable:
    """A runnable whose .invoke(messages) returns a RawAnswer (or None if unparseable)."""
    return make_chat_model(settings).with_structured_output(RawAnswer)
