# Pending work

Checkpoints from the [plan](superpowers/plans/2026-12-10-findoc-ai.md). Each one ends with a demo and the user's go.

## Tonight (submission 2026-12-10)

- [ ] Memory on Render is not yet read: the Metrics tab of the `tickmark` service in the Render dashboard (needs the user's sign-in). Locally the same image used 359 MB of 512 MB after a question.
- [ ] The Space `vaibhavshiroorkar/tickmark` holds the Deepfake Detection demo under a misleading name; the user may rename it (Space settings) to match its title.
- [ ] Per-visitor rate limit on the public demo's questions, if the shared Gemini quota runs out in practice.
- [ ] Verify upload through the UI by hand (the browser pane cannot pick local files; upload itself is verified through the API).
- [ ] Gemini quota for submission and interviews: Flash's 20/day is too small to demo on. Options: wait for the reset (about 13:30 IST), use a second free project's key, or a paid tier (needs the user's approval).
- [ ] The amber underline for unverified figures has not been seen live: no answer since the redesign had one. Check it the next time an answer has an unverified figure.
- [ ] When the backend is down or still starting, the UI shows "Request failed (502)": Vite's proxy answers 502, and `api.js` only words network errors as "Cannot reach the Tickmark server". Map 502/503/504 to that message too, with a test (the frontend has no test runner yet).
- [ ] OCR has no page or time limit: a 1,000-page scan would hold an upload request for 15 minutes or more. Cap scanned pages per upload, or move ingest to a background job. See SECURITY.md.
- [ ] False refusal: "How many employees ... fiscal 2025?" refused although 3,23,578 is on p10, p37, p78, p124. Added to `compare_search.py`; check after the UI if time allows.
- [ ] Tables flatten into rows and lose their column headers (Infosys p.30 puts standalone and consolidated FY25/FY24 on one line). The answer prompt now forbids labelling a figure unless the context states the label; this fixed one mislabelled "IFRS" figure on the net profit question. The number check cannot catch a value read from the wrong column. Real fix: table-aware extraction (below).

## After submission (suggestions)

- Eval set of ~20 labelled questions for a measured resume line. Seed: 9 questions in `backend/scripts/compare_search.py`. Add a second company's report so the glossary is not tuned to Infosys only.
- "Total borrowings" retrieval misses "debt-free" (lease-liability pages win). Revisit with the bigger eval set.
- Table-aware extraction with pdfplumber `extract_tables`.
- Two-column pages: pdfplumber reads straight across both columns, interleaving sentences (Infosys p.321, p.344). Crop each column before extracting.
- Prefix each chunk with its page's heading lines, so a chunk from the middle of a table keeps its column headers (seen on Infosys p.30, chunk c1).
- Cross-period and cross-company comparison.
