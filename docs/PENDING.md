# Pending work

Checkpoints from the [plan](superpowers/plans/2026-12-10-findoc-ai.md). Each one ends with a demo and the user's go.

## Tonight (submission 2026-12-10)

- [ ] Decide: add keyword (BM25) search next to vector search before checkpoint 5. Vector search missed the P&L pages for "consolidated revenue from operations" on Infosys.
- [ ] Checkpoint 5: RAG answer with page citations and refusal [core]
- [ ] Checkpoint 6: FastAPI upload, list and ask endpoints
- [ ] Checkpoint 7: React UI (upload, doc picker, chat)
- [ ] Checkpoint 8: metrics table + number check, CSV export
- [ ] Checkpoint 9: Docker, pytest, README with screenshots (tag v1.0.0)
- [ ] Checkpoint 10 (optional): OCR fallback with Tesseract
- [ ] Checkpoint 6 note: extracting the full report takes about 35 s, so upload needs a loading state (or background ingestion).
- [ ] Checkpoint 8 risk: tables flatten into rows and lose their column headers. Infosys p.30 puts standalone and consolidated FY25/FY24 revenue on one line. The metrics prompt must handle this.

## After submission (suggestions)

- Eval set of ~20 labelled questions for a measured resume line.
- Table-aware extraction with pdfplumber `extract_tables`.
- Two-column pages: pdfplumber reads straight across both columns, interleaving sentences (Infosys p.321, p.344). Crop each column before extracting.
- Prefix each chunk with its page's heading lines, so a chunk from the middle of a table keeps its column headers (seen on Infosys p.30, chunk c1).
- Cross-period and cross-company comparison.
- AWS EC2 + S3 deployment.
