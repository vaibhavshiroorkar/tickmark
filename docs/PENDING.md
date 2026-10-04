# Pending work

Checkpoints from the [plan](superpowers/plans/2026-12-10-findoc-ai.md). Each one ends with a demo and the user's go.

## Tonight (submission 2026-12-10)

- [ ] Verify upload through the UI by hand (the browser pane cannot pick local files; upload itself is verified through the API).
- [ ] Snapshot through the UI: code done and tested; the live run hit 503/429 on all three Gemini models. Retry when Gemini recovers.
- [ ] Gemini quota for submission and interviews: Flash's 20/day is too small to demo on. Options: wait for the reset (about 13:30 IST), use a second free project's key, or a paid tier (needs the user's approval).
- [ ] Checkpoint 9: Docker, pytest, README with screenshots (tag v1.0.0)
- [ ] Checkpoint 10 (optional): OCR fallback with Tesseract
- [ ] False refusal: "How many employees ... fiscal 2025?" refused although 3,23,578 is on p10, p37, p78, p124. Added to `compare_search.py`; check after the UI if time allows.
- [ ] Checkpoint 8 risk: tables flatten into rows and lose their column headers. Infosys p.30 puts standalone and consolidated FY25/FY24 revenue on one line. The metrics prompt must handle this.

## After submission (suggestions)

- Eval set of ~20 labelled questions for a measured resume line. Seed: 9 questions in `backend/scripts/compare_search.py`. Add a second company's report so the glossary is not tuned to Infosys only.
- "Total borrowings" retrieval misses "debt-free" (lease-liability pages win). Revisit with the bigger eval set.
- Table-aware extraction with pdfplumber `extract_tables`.
- Two-column pages: pdfplumber reads straight across both columns, interleaving sentences (Infosys p.321, p.344). Crop each column before extracting.
- Prefix each chunk with its page's heading lines, so a chunk from the middle of a table keeps its column headers (seen on Infosys p.30, chunk c1).
- Cross-period and cross-company comparison.
- AWS EC2 + S3 deployment.
