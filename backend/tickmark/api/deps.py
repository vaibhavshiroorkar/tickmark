"""Shared objects for the routes. Built once per process; tests swap them through
app.dependency_overrides."""

from functools import lru_cache
from typing import Annotated, Any

from fastapi import Depends, HTTPException

from tickmark.answer.llm import make_answer_llm, make_metric_llm
from tickmark.config import get_settings
from tickmark.ingest.registry import DocRecord, DocRegistry
from tickmark.search.store import VectorStore


@lru_cache
def get_store() -> VectorStore:
    s = get_settings()
    return VectorStore(s.chroma_dir, s.embed_model)


@lru_cache
def get_registry() -> DocRegistry:
    return DocRegistry(get_settings().docs_dir)


@lru_cache
def get_llm():
    return make_answer_llm(get_settings())


@lru_cache
def get_metric_llm():
    return make_metric_llm(get_settings())


def get_demo() -> bool:
    return get_settings().demo


StoreDep = Annotated[VectorStore, Depends(get_store)]
RegistryDep = Annotated[DocRegistry, Depends(get_registry)]
LLMDep = Annotated[Any, Depends(get_llm)]
MetricLLMDep = Annotated[Any, Depends(get_metric_llm)]
DemoDep = Annotated[bool, Depends(get_demo)]


def require_doc(registry: DocRegistry, doc_id: str) -> DocRecord:
    record = registry.get(doc_id)
    if record is None:
        raise HTTPException(404, f"No document with id {doc_id!r}")
    return record
