"""Request and response bodies."""

from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)

    @field_validator("question")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v.strip()


class Source(BaseModel):
    page: int
    text: str
    source: str  # "vector", "keyword" or "both"


class AskResponse(BaseModel):
    answer: str
    citations: list[int]
    insufficient: bool
    sources: list[Source]
    unverified: list[str]  # figures in the answer that no cited page prints


class Health(BaseModel):
    status: str
    version: str
    demo: bool  # uploads and re-extraction are off; the UI hides them
