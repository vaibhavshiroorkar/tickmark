# FinDoc AI design

Date: 2026-12-10. Status: approved by the user in chat.

## Intent

An analyst drops in an annual report and gets an analyst-ready company snapshot.
They can ask questions in a chat and get answers with page citations. Every
figure in an answer is checked against the page it cites.

The project is the lead project on a resume for the ValueAdd GET (Full-Stack)
application, due 2026-12-11 9:30 AM IST. ValueAdd sells equity research, credit
research and due diligence, so its analysts read annual reports all day. The
owner must be able to explain every core part in an interview.

## Goals

1. Page-wise PDF extraction that keeps the page number with every piece of text.
2. Chunking that keeps page metadata.
3. Local embeddings (Sentence Transformers `all-MiniLM-L6-v2`) in ChromaDB.
4. RAG answers through LangChain and Gemini, citing pages, and refusing with
   "insufficient evidence" when the retrieved text does not support an answer.
5. FastAPI endpoints for upload, document list and ask.
6. React UI: upload, document picker, chat with citations.
7. Metrics table (revenue, EBITDA, net profit, EPS, total debt) with value,
   unit, period and source page, exportable as CSV.
8. Number check: flag any figure in an answer or table that is not on its cited page.
9. Docker, pytest, README.
10. OCR fallback for scanned pages, if time allows.

## Non-goals (tonight)

AWS, agentic tool calling, the evaluation set, cross-period or cross-company
comparison, authentication, multiple users.

## Anti-goals

- A resume claim the code does not back up.
- Numbers shown to the user without a page they can check.
- An answer invented when the document is silent.

## Constraints

- Free tiers only. Gemini free tier, local embeddings, local ChromaDB.
- Windows 11 dev machine. Python 3.12 via uv. Node 24 for the frontend.
- Work in checkpoints. After each one, run it in front of the user and wait for
  their go. Each core checkpoint ends with: what the code does, the one decision
  that matters, and a likely interview question.

## Approaches considered

| Approach | Trade-off | Decision |
|---|---|---|
| Plain Python RAG (no framework) | Easiest to explain; JD and resume list LangChain | Rejected |
| Thin LangChain: LangChain for retriever and Gemini call, own code for extraction, chunking, citations, number check | Resume claim is true; the parts interviewers probe stay ours | Picked |
| Full LangChain (loaders, splitters, chains) | Fastest to write; hides page metadata handling the owner must explain | Rejected |

Alternative projects (earnings-call analyzer, multi-agent report generator,
invoice/KYC OCR) were dropped in a side chat for weaker JD fit or higher risk.

## Decided

- Monorepo: `backend/` (Python package `findoc`), `frontend/` (Vite + React, plain JS).
- `.env` at the repo root holds `GEMINI_API_KEY`. Never committed.
- Citations are page numbers carried on every chunk from extraction onward.
- The LLM must answer in JSON with the pages it used; the backend rejects any
  cited page that was not among the retrieved chunks.
- Metrics table and number check come before OCR.

## Left to the builder

Chunk size and overlap, prompt wording, Gemini model choice (check what the key
can use), UI styling.
