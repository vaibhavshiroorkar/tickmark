# Security

Tickmark accepts uploaded files, loads a downloaded model and holds an API key.

## What is worth protecting

- The Gemini API key (costs quota, tied to the owner's Google account).
- Uploaded reports (may be non-public in a real deployment).
- The host running the backend.

## Vulnerabilities and countermeasures

| Risk | Label | Countermeasure | Status |
|---|---|---|---|
| Key committed to git | Verified risk | `.env` gitignored; `.env.example` holds a placeholder | Done |
| Key leaked in logs or URLs | Assumed | Key sent in the `x-goog-api-key` header, never printed | Done (check script) |
| Malicious or huge PDF crashes or exhausts the server | Assumed | 50 MB limit (413), `%PDF-` magic-byte check, unreadable PDFs return 400; client path stripped from filenames. No page-count or time limit yet | Partly done (verified by tests) |
| Scanned PDF ties up the CPU (OCR) | Assumed | OCR runs only on pages with no text layer and an image, at about 1 to 1.5 s a page per core. A 50 MB scan can still hold hundreds of pages, and the upload request waits for all of them. The public demo refuses uploads, so it never runs OCR | Open: no scanned-page cap or time limit (PENDING) |
| Crafted image in a PDF exploits the image decoders | Unknown | Page images are decoded by pdfium (rendering) and Tesseract's Leptonica. Both are mature but parse attacker-controlled data; the container runs as a non-root user | Accepted; keep the image updated |
| Prompt injection inside a PDF steers the LLM | Assumed | Answers must cite retrieved pages; numbers checked against pages; no tools given to the LLM | Partly planned |
| Downloaded embedding model is tampered with | Assumed low | fastembed pulls the ONNX export of MiniLM by name from Hugging Face; not pinned to a revision or hash | Open |
| API open to anyone on the network | Verified (no auth) | Bind to localhost for dev; auth is a non-goal for v1 | Accepted for v1 |
| Public demo visitors use up the Gemini quota | Assumed | `TICKMARK_DEMO=true` on the public demo: uploads return 403 and the snapshot is never re-extracted (verified by tests). Questions still call Gemini; the free tier's own limits cap the cost at zero, and a 429 is shown as a plain message | Done; no per-visitor rate limit |
| Key leaks through the deploy | Assumed | Render stores it as an environment variable (`sync: false` in `render.yaml`, so it is never in the repo); the root `.dockerignore` keeps `.env` and `data/` out of the build context | Done |
| Demo data swapped for something else | Assumed | `deploy/seed.py` checks both `demo-data` downloads against pinned SHA-256 hashes and fails the build on a mismatch | Done |

## Reporting a problem

Open an issue on the GitHub repository, or contact the owner directly for
anything sensitive.
