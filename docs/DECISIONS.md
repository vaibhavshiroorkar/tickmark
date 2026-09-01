# Decision log

## 2026-12-10: Thin LangChain

LangChain wraps the retriever (langchain-chroma) and the Gemini call
(langchain-google-genai, structured output). Extraction, chunking, citation
checks and the number check are our own code. Plain Python would be easier to
explain, but the JD and resume list LangChain. Full LangChain would hide the
page-metadata handling an interviewer will ask about.

## 2026-12-10: Python 3.12, not 3.14

PyTorch, Sentence Transformers and ChromaDB lag new Python releases. 3.12 is
safe. Verified: `uv add` resolved and installed every dependency on 3.12.

## 2026-12-10: Gemini model `gemini-3.5-flash`

Verified with `scripts/check_gemini.py` on 2026-12-10. `gemini-2.5-flash`
returns 404 ("no longer available to new users"). `gemini-3.8-flash` and
`gemini-3.7-flash` returned 503 (overloaded) at the time. `gemini-3.5-flash`
and `gemini-3.5-flash-lite` both answered. Flash-Lite is the fallback.
Free-tier rate limits: unknown (search results were inconsistent). Check the
AI Studio rate-limit page; a 429 means the daily quota is used up.

## 2026-12-10: Embeddings `all-MiniLM-L6-v2`, local

Small (about 90 MB), fast on CPU, free, and well known. A finance-tuned or
larger model may retrieve better; measure with the eval set before switching.
