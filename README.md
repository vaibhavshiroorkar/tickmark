# FinDoc AI

Annual report in, cited answers and a checked metrics table out.

Upload a company's annual report (PDF). Ask questions and get answers that cite
the pages they came from. When the report does not contain the answer, FinDoc
says so instead of guessing.

Status: in development (v0.1.0). See [docs/PENDING.md](docs/PENDING.md).

## Run

Needs Python 3.12 via [uv](https://docs.astral.sh/uv/) and a Gemini API key.

```powershell
copy .env.example .env   # then put your GEMINI_API_KEY in .env
cd backend; uv sync; uv run python scripts/check_gemini.py
```

## Test

```powershell
cd backend; uv run pytest
```

## Docs

- Design: [docs/superpowers/specs/2026-12-10-findoc-ai-design.md](docs/superpowers/specs/2026-12-10-findoc-ai-design.md)
- Plan: [docs/superpowers/plans/2026-12-10-findoc-ai.md](docs/superpowers/plans/2026-12-10-findoc-ai.md)
- Decisions: [docs/DECISIONS.md](docs/DECISIONS.md)
- Security: [docs/SECURITY.md](docs/SECURITY.md)
