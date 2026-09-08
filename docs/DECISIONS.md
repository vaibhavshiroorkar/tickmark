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

## 2026-12-10: Citations use PDF page numbers, not printed ones

Infosys AR 2024-25 PDF page 30 is printed as page 58. We cite the PDF page
(what a viewer's page box and `#page=N` links use), because printed numbers
are missing on some pages and restart between sections. The UI should say
"PDF page".

## 2026-12-10: Chunks of 1000 chars, 150 overlap, one page each

Large enough to hold a table block with its row labels, small enough that
the top 6 chunks fit easily in the prompt. Chunks never cross pages, so each
has one citable page. Not tuned yet; the eval set should decide.

## 2026-12-10: Embeddings `all-MiniLM-L6-v2`, local

Small (about 90 MB), fast on CPU, free, and well known. A finance-tuned or
larger model may retrieve better; measure with the eval set before switching.
