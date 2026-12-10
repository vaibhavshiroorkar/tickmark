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

## 2026-12-10: Hybrid search (BM25 + vectors, fused by rank) as the default

Measured with `scripts/compare_search.py` on Infosys AR 2024-25, 5 labelled
questions, top 6 (a hit is relevant if its page contains the answer figure):

| Query style | Vector: answered / relevant chunks | Hybrid: answered / relevant chunks |
|---|---|---|
| Full questions | 5/5, 13/30 | 5/5, 13/30 |
| Short keywords | 3/5, 8/30 | 4/5, 12/30 |

A tie on full questions, a clear win on short ones. Users and the metrics
step both send short, exact-term queries, so hybrid is the default. Five
questions is small; the eval set should confirm it.

Fusion uses reciprocal rank (1 / (60 + rank)), because cosine and BM25
scores are on different scales. BM25 uses Lucene's IDF: the classic Okapi IDF
is zero for a term in half the chunks, which made exact matches score
nothing in short documents (regression test in `tests/test_keyword.py`).
`rank-bm25` 0.2.2 has had no release since 2022; it is small, pure Python,
and easy to replace with `bm25s` if needed.

## 2026-12-10: Retrieval scored by chunk, not page; finance glossary

The checkpoint 5 demo refused "consolidated net profit" although the answer
pages were retrieved. The retrieved chunks from those pages did not contain
the figure: the report says "Profit attributable to owners of the Company
26,713", and the answer chunk ranked 7th. The model was right to refuse.

Two fixes:
1. `scripts/compare_search.py` now scores by chunk text, since the model sees
   chunks. Scoring by page had overstated retrieval quality.
2. `tickmark/search/glossary.py` appends report wording to the query ("net profit" ->
   "profit for the year", "profit attributable to owners of the company").

Measured, 9 labelled questions, answer chunk in top 6:
vector 7/9, hybrid 7/9, hybrid + glossary 8/9. The failed demo question now
ranks its answer chunk 1st, and Gemini answers it correctly with citations.
Still missing: "total borrowings" (Infosys is debt-free; lease-liability
pages crowd it out); the model refuses, which is the safe failure. Not tuned
further, to avoid overfitting nine questions from one report.

## 2026-12-10: Gemini free-tier limits; Flash-Lite first, with fallbacks

Verified from the 429 responses on 2026-12-10:
- `gemini-3.5-flash` free tier: 5 requests a minute and **20 requests a day**
  per model (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`, value 20;
  the quota is reported against `gemini-3.6-flash`). Daily quotas reset at
  midnight Pacific, about 13:30 IST.
- `gemini-3.8-flash`, `3.7-flash` and `3.1-flash-lite` returned 503 "high
  demand" repeatedly; `3.5-flash-lite` intermittently.

Changes:
1. The snapshot makes one Gemini call for all five metrics instead of five
   parallel calls. Five calls used a whole minute's quota and failed in the UI.
2. Default model `gemini-3.5-flash-lite`, then `gemini-3.5-flash`, then
   `gemini-3.8-flash` via LangChain `with_fallbacks`, one retry each.
   Flash-Lite matched Flash on the Infosys snapshot (4/4 values correct and
   verified, single call, 6.4 s). Its chat answers were correct but wordier
   (one needless "crore or million" hedge). Flash-Lite's daily limit: unknown.

What would change this: a paid tier (not approved; free tiers only), or
Flash-Lite quality falling short on the eval set.

## 2026-12-10: Gemini temperature left at default

Assumed: Google advises keeping Gemini 3-series models at their default
temperature. Not checked for 3.5. Determinism matters less here because
citations and figures are checked in code.

## 2026-12-10: Embeddings `all-MiniLM-L6-v2`, local

Small (about 90 MB), fast on CPU, free, and well known. A finance-tuned or
larger model may retrieve better; measure with the eval set before switching.

## 2026-12-10: Hosting the public demo on Render, with fastembed

Hugging Face Docker Spaces need PRO now (verified: creating one returned 402
with that reason), so the free plan for the demo fell through.

Criteria, in order: no cost; no card needed; enough RAM for the backend;
little to run and patch; wake time a reviewer will tolerate.

Measured on this machine: the backend uses 696 MB resident after warm-up with
PyTorch (1.4 GB committed). PyTorch is there only to run MiniLM. A spike ran
the same model through fastembed (ONNX Runtime): vectors matched exactly
(cosine 1.000000 on four queries), and a process with every other app import,
the model, a Chroma query and a BM25 index over the 1,512 Infosys chunks used
237 MB.

| Option | Cost | Card | RAM | Upkeep | Fits now? |
|---|---|---|---|---|---|
| Render free web service | Free, 750 h/month (verified, docs) | None (assumed) | 512 MB, 0.1 CPU (verified, docs) | None; sleeps after 15 min, wakes in about a minute (verified, docs) | Only after the fastembed swap |
| Koyeb free instance | Free (docs); 2026 reports of a card hold (unknown) | Unknown | 512 MB, 0.1 vCPU (verified, docs) | None | Only after the swap |
| Google Cloud Run | Free tier 240k vCPU-s, 450k GiB-s a month (verified, pricing page) | Billing account needed (assumed) | Up to several GB | Low | Yes, even with PyTorch |
| Oracle Always Free VM | Free; reportedly halved to 2 OCPU / 12 GB in 2026 (assumed, news) | Needed (assumed) | 12 GB | High: a whole server | Yes |
| Modal | 30 USD monthly credits (assumed, several sources) | Unclear | Configurable | Low | Yes |
| Hugging Face PRO | Paid | Needed | 16 GB (assumed) | None; script ready | Yes |

Recommendation: swap sentence-transformers for fastembed, then host on Render's
free tier. The swap is lossless, removes PyTorch (a smaller image, faster
builds) and leaves about 270 MB of headroom. Runner-up: Cloud Run, if a card
on a billing account is acceptable. What would change it: the app going over
512 MB on Render, or 0.1 CPU making answers too slow to demo.

Decided: the user chose the recommendation. After the swap, search gave the
same ranked pages on all 10 labelled questions, and the demo container used
359 MB after a question under a 512 MB limit (verified locally with Docker at
0.5 CPU; Render's 0.1 CPU is not yet measured).

## 2026-12-10: OCR with Tesseract, with a cleanup step

Scanned pages are read with Tesseract through pytesseract.

| Option | Needs PyTorch | Installs as | License | Notes |
|---|---|---|---|---|
| Tesseract (pytesseract) | No (verified) | one apt package | Apache-2.0 | Named in the ValueAdd JD; already ran in the v1.0 image |
| RapidOCR | No (assumed) | pip, ONNX models | Apache-2.0 | Runner-up: no system package, but models download at first run |
| EasyOCR, Surya, docTR | Yes (assumed) | pip, large | mixed | Out: the backend just dropped PyTorch to fit a 512 MB host |

Measured, not assumed, in a Linux container with Tesseract 5.5 on five
Infosys pages (30, 31, 276, 277, 346), counting numbers kept against the
text layer:

| Input | Raw OCR | Median filter + contrast stretch | Black/white threshold |
|---|---|---|---|
| Clean render | 98.4% | 97.0% | not run |
| Mild fake scan (tilt, blur, grey paper) | 96.2% | 95.1% | 80.8% |
| Noisy fake scan (plus speckle) | 21.1% | 90.3% | 80.0% |

The cleanup costs about a point on clean pages and saves the noisy ones, so it
always runs. Fake scans are not real scans: the noisy-scan figure through the
full ingest path was 81.9%. What would change this: a real scanned report
where Tesseract does badly on tables; then try RapidOCR on the same pages.
