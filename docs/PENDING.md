# Pending work

Checkpoints from the [plan](superpowers/plans/2026-12-10-findoc-ai.md). Each one ends with a demo and the user's go.

## Tonight (submission 2026-12-10)

- [ ] Checkpoint 2: page-wise PDF extraction with page metadata [core]
- [ ] Checkpoint 3: page-aware chunking [core]
- [ ] Checkpoint 4: Sentence Transformers + ChromaDB, raw search demo [core]
- [ ] Checkpoint 5: RAG answer with page citations and refusal [core]
- [ ] Checkpoint 6: FastAPI upload, list and ask endpoints
- [ ] Checkpoint 7: React UI (upload, doc picker, chat)
- [ ] Checkpoint 8: metrics table + number check, CSV export
- [ ] Checkpoint 9: Docker, pytest, README with screenshots (tag v1.0.0)
- [ ] Checkpoint 10 (optional): OCR fallback with Tesseract
- [ ] User: download a real annual report PDF into `data/samples/` (sites block scripted downloads)

## After submission (suggestions)

- Eval set of ~20 labelled questions for a measured resume line.
- Table-aware extraction with pdfplumber `extract_tables`.
- Cross-period and cross-company comparison.
- AWS EC2 + S3 deployment.
