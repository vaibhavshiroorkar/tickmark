# Tickmark

[![CI](https://github.com/vaibhavshiroorkar/Tickmark/actions/workflows/ci.yml/badge.svg)](https://github.com/vaibhavshiroorkar/Tickmark/actions/workflows/ci.yml)

Annual report in, analyst-ready company snapshot out.

Live demo, with the Infosys 2024-25 report loaded:
[huggingface.co/spaces/vaibhavshiroorkar/tickmark-app](https://huggingface.co/spaces/vaibhavshiroorkar/tickmark-app).
It sleeps when idle, so the first visit can take about a minute.

Upload a company's annual report (PDF). Tickmark builds a snapshot of the key
figures (revenue, operating profit, net profit, EPS, borrowings), each with its
unit, period and page, and checks that every value is printed on the page it
cites. Then you can ask questions in plain English. Answers cite their pages,
and any figure that is not on a cited page is flagged. When the report does not
hold the answer, Tickmark says so instead of guessing.

![Home screen: what the app does, and the Infosys snapshot as a worked example](docs/screenshots/home.png)

Inside a report: the snapshot, a cited answer, and the cited page open beside it.

![Snapshot, a cited answer, and the cited page open beside it](docs/screenshots/answer-with-source.jpg)

## How it works

1. **Extract** each page's text with pdfplumber, keeping PDF page numbers.
2. **Chunk** into 1000-character passages that never cross a page.
3. **Search** with both embeddings (all-MiniLM-L6-v2 in ChromaDB) and BM25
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
Hybrid search found the answer passage for 8 of 9 labelled questions, against
7 of 9 for vector search alone (`backend/scripts/compare_search.py`). Known
miss: the employee count gets a false refusal.

## Run

Needs Python 3.12 with [uv](https://docs.astral.sh/uv/), Node 24, and a free
Gemini API key in `.env`:

```powershell
copy .env.example .env
```

Backend (port 8000):

```powershell
cd backend; uv sync; uv run uvicorn tickmark.api.app:app --port 8000
```

Frontend (opens on http://localhost:5173):

```powershell
cd frontend; npm install; npm run dev
```

With Docker, both in one command, on http://localhost:8080. It needs the same
`.env` with `GEMINI_API_KEY`. The first build takes several minutes and the
backend image is about 5 GB (CPU PyTorch and the embedding model).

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
deploy/space/      the Hugging Face Space image
```

## Deploy

The public demo runs as one container on a Hugging Face Space: the API serves
the React build, `TICKMARK_DEMO=true` turns uploads and re-extraction off, and
the Infosys report is ingested at build time. Deploy with:

```powershell
powershell -File scripts/deploy_space.ps1
```

It needs `hf auth login` once, and `GEMINI_API_KEY` added as a secret in the
Space's settings. The key never leaves this machine otherwise.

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
- Scanned (image-only) pages have no text yet. OCR is planned.

## Docs

- Design: [docs/superpowers/specs/2026-12-10-findoc-ai-design.md](docs/superpowers/specs/2026-12-10-findoc-ai-design.md)
- Decisions: [docs/DECISIONS.md](docs/DECISIONS.md)
- Open work: [docs/PENDING.md](docs/PENDING.md)
- Changes: [docs/CHANGELOG.md](docs/CHANGELOG.md)
- Security: [docs/SECURITY.md](docs/SECURITY.md)
