# Changelog

## Unreleased

- OCR for scanned pages (`tickmark.ingest.ocr`): a page with no text layer but an image is rendered at 300 dpi, cleaned (median filter, contrast stretch) and read with Tesseract, in parallel. Measured on five Infosys pages: 97.0% of numbers kept on clean renders, 81.9% on noisy fake scans (41.6% before the cleanup), all four headline figures found. A fully scanned PDF on a server without Tesseract is refused with a message saying why; a partly scanned one keeps its text pages and logs a warning. The backend image and CI install Tesseract again. `scripts/ocr_check.py` measures number accuracy.
- The public demo is live at https://tickmark-7b8v.onrender.com (Render free tier, deployed from `render.yaml`). Checked on 2026-12-10: health reports 1.2.0 in demo mode, the snapshot has 4 of 4 figures verified, two questions were answered correctly with citations in 3.6 s and 14.2 s, and uploads are refused with 403.

## 1.2.0 - 2026-12-10

- Embeddings run through fastembed (ONNX Runtime) instead of sentence-transformers and PyTorch. Same MiniLM model and identical vectors (cosine 1.000000), so `compare_search.py` gives the same ranked pages as before (hybrid 8/10, vector 7/10). Backend memory fell from 696 MB to 387 MB at peak after a question; startup warm-up from about 30 s to 2 s; the test suite from 26 s to 11 s; the demo image is 1.94 GB.
- Public demo on Render's free tier: `render.yaml` and `deploy/Dockerfile`. The image downloads the Infosys report and its recorded snapshot from the `demo-data` release, checks their SHA-256 and ingests the report at build time. Verified locally under a 512 MB limit: 359 MB after a question, uploads refused with 403, snapshot 4 of 4 verified.
- Code layout: the Python package is now `tickmark`, grouped by pipeline stage into `ingest/`, `search/`, `answer/` and `api/`. The GitHub repo is renamed `Tickmark`. Env vars `FINDOC_*` become `TICKMARK_*`; the compose volume is now `tickmark-data`, so a Docker setup from 1.1.0 starts empty.
- Cleanup: `api.py` split into app, routes, dependencies, error handlers and schemas; keyword search and the LLM module no longer need import workarounds; both prompts share one context formatter; the snapshot cache uses the registry's atomic write; command-line demos moved from library modules to `backend/scripts/` (`inspect_pdf.py`, `ingest.py`, `ask.py`). The backend image no longer installs Tesseract, which nothing used.
- Fix: `/api/health` reported version 0.1.0; it now reads the installed package version (regression test added).
- Demo mode for a public single-container deploy: the API serves the React build (`TICKMARK_STATIC_DIR`), and `TICKMARK_DEMO=true` turns off uploads and snapshot re-extraction. Hugging Face Docker Spaces turned out to need PRO, so the deploy moved to Render (1.2.0).

## 1.1.0 - 2026-12-10

- Renamed the app to Tickmark, after the marks auditors put on a figure once it is checked against its source, which is what the number check does. The Python package keeps the name `findoc` and the GitHub repo keeps `FinDocAI`.
- Source pane: the PDF opens with `navpanes=0`, which hides Chrome's thumbnail sidebar. The sidebar filled the narrow pane and pushed the page aside, which made the page counter look one off. Page numbering itself was checked and is right: stored page 30 and PDF page 30 both hold the 1,62,990 revenue figure, and the viewer shows 30 / 369.
- README opens with a screenshot of the home screen.
- Docker verified: both images build (backend 5.09 GB, frontend 94 MB) and the stack serves the site and API through nginx. A 2-page PDF uploaded through it, and a question got the right answer citing page 2. The host port is now set by `TICKMARK_PORT` (default 8080).
- GitHub Actions CI (`.github/workflows/ci.yml`): lock check, ruff and pytest for the backend, `npm ci` and build for the frontend, on pushes to `main` and on pull requests. A `pre-push` hook in `.githooks/` runs `scripts/ci_local.ps1` before each push.
- Home screen: the app now opens on a short statement of what Tickmark does, an upload button, and the recorded Infosys snapshot as a worked example, instead of jumping into the first report. When the Infosys report is loaded, the example's page links open it at that page. The Tickmark name in the sidebar returns home. The snapshot table is one shared component (`MetricsTable`) used by both the live snapshot and the example.
- Frontend redesign after studying Screener.in, the tool Indian analysts use: IBM Plex Sans with tabular figures instead of a serif, white working surface on a cool grey canvas, one blue for links. The snapshot reads like a statement table: basis, period and unit stated once in the caption, values right-aligned, plain page links with a small check. Citations sit at the end of the answer like footnotes. Figures are no longer highlighted; only ones the number check could not find get an amber dotted underline. Starter questions are plain links.
- Snapshot no longer shows "not found" for a metric with no value (Total borrowings): there was nothing to check.
- Answer prompt: when standalone and consolidated figures both exist, answer with consolidated unless asked. Fixed a net profit answer that led with the standalone figure.

## 1.0.0 - 2026-12-10

- Dockerfiles for backend (CPU PyTorch, Tesseract, embedding model baked in, non-root user) and frontend (nginx serving the build and proxying `/api`), plus `docker-compose.yml`. Not yet built: Docker Desktop would not start.
- PyTorch pinned to the CPU-only index: the lockfile had 15 NVIDIA CUDA packages, now 0.
- `scripts/ci_local.ps1`: lock check, ruff, pytest, frontend install and build.
- Answer prompt: never label a figure (standalone, consolidated, IFRS, a year) unless the context states it, and give only the figure asked for. Fixed a net profit answer that added a mislabelled second figure.
- README with screenshots, results on the Infosys report, and known limits.

- Page-wise PDF extraction (`findoc.extract`) with 1-based page numbers; empty pages kept and marked; non-PDFs raise `InvalidPDFError`. Infosys AR 2024-25: 369 pages, 1.18M chars, 35 s.
- Page-aware chunking (`findoc.chunking`): up to 1000 chars, 150 overlap, cut between words, newlines kept, never crosses a page. Infosys AR 2024-25: 1512 chunks, median 4 per page.
- Embeddings and vector search (`findoc.store`, `findoc.ingest`, `findoc.registry`): MiniLM vectors in a persistent Chroma collection (cosine), search filtered by document, content-hash doc ids so re-uploads are no-ops, full page text kept for the number check. Infosys AR 2024-25 ingests in 79 s; searches take 16-40 ms.
- Hybrid search: BM25 keyword index (Lucene IDF, bigrams, Indian number tokens) fused with vector search by reciprocal rank. `scripts/compare_search.py` measures both on labelled questions.
- RAG answers (`findoc.rag`, `findoc.llm`): Gemini via LangChain structured output returns answer, pages and an insufficient flag; citations to pages that were not retrieved are dropped; an answer with no valid citation becomes a refusal. Prompt tells the model to ignore instructions inside the PDF.
- REST API (`findoc.api`): upload (PDF only, 50 MB limit, magic-byte check), list, ask, and source-PDF endpoints. Gemini quota and overload errors map to 429 and 503 with plain messages. Startup warm-up cuts the first question from 33 s to about 3 s.
- Number check (`findoc.numcheck`): every figure in an answer must be printed on a cited page (Indian and Western grouping, accounting negatives, years and page numbers skipped); others are returned as `unverified` and flagged in the UI.
- Company snapshot (`findoc.metrics`): revenue, operating profit/EBITDA, net profit, basic EPS and total borrowings in one structured Gemini call, each with unit, period, basis and page, `verified` set in code. Cached per report; `GET /metrics` and `/metrics.csv` (UTF-8 BOM for Excel). Infosys: 4/4 values correct and verified, borrowings reported as lease liabilities only.
- Gemini fallback chain (Flash-Lite, Flash, 3.8 Flash), configurable with `GEMINI_MODEL` and `GEMINI_FALLBACK_MODELS`; 429 message explains the free-tier limits.
- React UI (`frontend/`, Vite): upload with elapsed-time status, report picker, per-report question thread, figures marked in answers, page-citation tabs that open the PDF at that page beside the answer with the passages used, refusal state, error banner, responsive down to mobile. Fonts bundled (no Google Fonts requests).
- Finance glossary query expansion (`findoc.glossary`); retrieval eval now scores by chunk, 9 labelled questions.

## 0.1.0 - 2026-12-10

- Project setup: uv backend on Python 3.12, settings from the repo-root `.env`.
- `scripts/check_gemini.py` lists the models the key can call and makes one test call.
- Design, plan, decision log and security notes.
