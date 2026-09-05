# Changelog

## Unreleased

- Page-wise PDF extraction (`findoc.extract`) with 1-based page numbers; empty pages kept and marked; non-PDFs raise `InvalidPDFError`. Infosys AR 2024-25: 369 pages, 1.18M chars, 35 s.

## 0.1.0 - 2026-12-10

- Project setup: uv backend on Python 3.12, settings from the repo-root `.env`.
- `scripts/check_gemini.py` lists the models the key can call and makes one test call.
- Design, plan, decision log and security notes.
