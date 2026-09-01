# Security

FinDoc AI accepts uploaded files, loads a downloaded model and holds an API key.

## What is worth protecting

- The Gemini API key (costs quota, tied to the owner's Google account).
- Uploaded reports (may be non-public in a real deployment).
- The host running the backend.

## Vulnerabilities and countermeasures

| Risk | Label | Countermeasure | Status |
|---|---|---|---|
| Key committed to git | Verified risk | `.env` gitignored; `.env.example` holds a placeholder | Done |
| Key leaked in logs or URLs | Assumed | Key sent in the `x-goog-api-key` header, never printed | Done (check script) |
| Malicious or huge PDF crashes or exhausts the server | Assumed | Size limit, PDF check, extraction errors return 400 | Planned (checkpoint 6) |
| Prompt injection inside a PDF steers the LLM | Assumed | Answers must cite retrieved pages; numbers checked against pages; no tools given to the LLM | Partly planned |
| Downloaded embedding model is tampered with | Assumed low | Pulled from the official Hugging Face repo by name | Open |
| API open to anyone on the network | Verified (no auth) | Bind to localhost for dev; auth is a non-goal for v1 | Accepted for v1 |

## Reporting a problem

Open an issue on the GitHub repository, or contact the owner directly for
anything sensitive.
