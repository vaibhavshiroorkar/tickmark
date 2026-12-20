# Tickmark

[![CI](https://github.com/vaibhavshiroorkar/Tickmark/actions/workflows/ci.yml/badge.svg)](https://github.com/vaibhavshiroorkar/Tickmark/actions/workflows/ci.yml)

Tickmark extracts financial figures from annual report PDFs and links each one to its source page.
It uses retrieval-augmented generation (RAG) to answer questions, then checks the numbers in each answer against the cited pages.

**[Open the Infosys report](https://tickmark-7b8v.onrender.com/)** and look for revenue from operations.
Click page 30. Can you find the same figure in the PDF?
The demo uses the 2024-25 report with uploads off. The server can take a minute to start.

![Tickmark showing a financial question, an answer and its cited PDF page side by side](docs/screenshots/answer-with-source.jpg)

## Try the number checker offline

The clip shows three runs of the checker against a sample page.

![Tickmark accepts a different comma format, flags a changed digit and misses a wrong label](docs/screenshots/number-check.gif)

From the repo root, run this with Python 3.12. It needs no packages or API key.

```sh
cd backend
python tickmark/answer/numcheck.py
```

The sample page prints `1,62,990`. The checker accepts `162,990` and flags `162,900`.
Try changing the claim yourself.

```sh
python tickmark/answer/numcheck.py "Profit was INR 162,990 crore."
```

This passes the number check even though the page says *revenue*. A matching number alone cannot verify the label, year or unit.

To try your own PDF, [run Tickmark locally](#run). The [home screen](docs/screenshots/home.png) shows the table you can export as CSV.

## How it works

1. **Extract** each page's text with pdfplumber, keeping PDF page numbers.
2. **Chunk** into 1000-character passages that never cross a page.
3. **Search** with both embeddings (all-MiniLM-L6-v2 through fastembed, in ChromaDB) and BM25
   keywords, merged with reciprocal rank fusion. A small finance glossary adds
   report wording ("net profit" also searches "profit for the year").
4. **Answer** with Gemini through LangChain, as structured output: the answer,
   the pages it used, and whether the context was insufficient.
5. **Check in code, not in the model.** Citations to pages that were not
   retrieved are dropped. Each figure in the answer must be printed on a cited
   page, or it is flagged.

The snapshot uses the same search and one structured Gemini call for all five
metrics. `verified` is set by code. Export it as CSV.

## Results on the Infosys 2024-25 report (369 pages)

Verified in the UI on 2026-12-10:

| Metric | Value | PDF page | Checked |
|---|---|---|---|
| Revenue from operations | 1,62,990 crore | 30 | yes |
| Operating profit | 34,424 crore | 346 | yes |
| Net profit | 26,750 crore | 276 | yes |
| Basic EPS | 64.50 per share | 277 | yes |
| Total borrowings | none: debt is lease liabilities only | 262 | not applicable |

Off-topic questions (the FIFA World Cup, a fiscal 2030 forecast) are refused.
Hybrid search found the answer passage for 8 of 10 labelled questions, against
7 of 10 for vector search alone (`backend/scripts/compare_search.py`). Known
miss: the employee count gets a false refusal.

## Run

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 24, and a free
Gemini API key in `.env`:

```powershell
copy .env.example .env
```

Backend (port 8000). Scanned PDFs also need [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) on the PATH; without it, text PDFs work and fully scanned ones are refused with a message saying why:

```powershell
cd backend; uv sync; uv run uvicorn tickmark.api.app:app --port 8000
```

Frontend (opens on http://localhost:5173):

```powershell
cd frontend; npm install; npm run dev
```

With Docker, both in one command, on http://localhost:8080. It needs the same
`.env` with `GEMINI_API_KEY`. The first build takes a few minutes.

```powershell
docker compose up --build
```

If port 8080 is taken, set another one first:

```powershell
$env:TICKMARK_PORT = "8090"
```

## Code layout

```
backend/tickmark/
  ingest/    PDF -> pages -> chunks, and the record of each report
  search/    vector + BM25 keyword search, rank fusion, finance glossary
  answer/    Gemini calls, cited answers, the snapshot, the number check
  api/       FastAPI app, routes, dependencies, error mapping
backend/scripts/   command-line tools: inspect a PDF, ingest, ask, compare search
frontend/src/      React app (components/ holds one file per panel)
deploy/           the public demo's image and its build-time seed step
```

## Deploy

The [public demo](https://tickmark-7b8v.onrender.com) is one free [Render](https://render.com) web service, set up by
[render.yaml](render.yaml). The API serves the React build,
`TICKMARK_DEMO=true` turns uploads and re-extraction off, and the image
ingests the Infosys report at build time from the repo's `demo-data` release.
It runs in 512 MB: the container used 359 MB after a question under a 512 MB
limit. Free services sleep after 15 minutes idle and take about a minute to
wake.

To deploy: in Render, choose New, then Blueprint, pick this repo, and paste
`GEMINI_API_KEY` when asked. Pushes to `main` redeploy it. To try the same
image locally:

```powershell
docker build -f deploy/Dockerfile -t tickmark-demo .
```

```powershell
docker run --rm -p 8080:10000 --env-file .env tickmark-demo
```

## Test

All checks (lock file, lint, tests, frontend build):

```powershell
powershell -File scripts/ci_local.ps1
```

GitHub Actions runs the same checks on every push to `main` and on pull requests ([.github/workflows/ci.yml](.github/workflows/ci.yml)). To run them before each push, enable the hook once per clone:

```powershell
git config core.hooksPath .githooks
```

## Limits

- Gemini's free tier allows 5 requests a minute, and 20 a day on
  `gemini-3.5-flash`. Tickmark uses Flash-Lite first and falls back to other
  models. See [docs/DECISIONS.md](docs/DECISIONS.md).
- Table rows lose their column headers in plain-text extraction, so the model
  can misread which column a figure is from. The page check catches values that
  are not on the page, but not a value taken from the wrong column.
- Scanned pages are read with OCR (Tesseract), about 1 to 1.5 s a page. On five Infosys pages turned into fake scans, OCR kept 97% of the numbers on clean images and 82% on noisy ones, and all four headline figures (`backend/scripts/ocr_check.py` measures the clean case). A real scan can do worse, and a wrongly read digit makes the page check fail rather than pass. The public demo does not take uploads, so it does not run OCR.

## Docs

- Design: [docs/superpowers/specs/2026-12-10-findoc-ai-design.md](docs/superpowers/specs/2026-12-10-findoc-ai-design.md)
- Decisions: [docs/DECISIONS.md](docs/DECISIONS.md)
- Open work: [docs/PENDING.md](docs/PENDING.md)
- Changes: [docs/CHANGELOG.md](docs/CHANGELOG.md)
- Security: [docs/SECURITY.md](docs/SECURITY.md)
