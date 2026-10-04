import { useEffect, useRef, useState } from "react";
import Figures from "./Figures.jsx";
import Snapshot from "./Snapshot.jsx";

const STARTERS = [
  "What was consolidated revenue from operations this year?",
  "What final dividend per share was recommended?",
  "What was net profit, and how did it change from last year?",
];

function Exchange({ msg, activePage, onCite }) {
  return (
    <article className="exchange">
      <p className="question">{msg.question}</p>

      {msg.status === "pending" && <p className="answer pending">Searching the report...</p>}

      {msg.status === "error" && (
        <p className="answer error" role="alert">{msg.error}</p>
      )}

      {msg.status === "done" && msg.insufficient && (
        <div className="answer refused">
          <p>{msg.answer}</p>
          <p className="refused-note">
            FinDoc answers only from this report. If the report should cover
            this, ask again using its own terms, such as a statement or note name.
          </p>
        </div>
      )}

      {msg.status === "done" && !msg.insufficient && (
        <div className="answer">
          <p><Figures text={msg.answer} /></p>
          {msg.unverified?.length > 0 && (
            <p className="unchecked-note">
              Not printed on the cited pages: {msg.unverified.join(", ")}. The model may have
              worked these out or taken them from elsewhere. Check before using.
            </p>
          )}
          <div className="cites" aria-label="Source pages">
            {msg.citations.map((p) => (
              <button
                key={p}
                className={activePage === p ? "cite active" : "cite"}
                onClick={() => onCite(msg.id, p)}
                title={`Open PDF page ${p}`}
              >
                p. {p}
              </button>
            ))}
          </div>
        </div>
      )}
    </article>
  );
}

export default function Thread({ doc, messages, active, onAsk, onCite, onOpenPage }) {
  const [draft, setDraft] = useState("");
  const end = useRef(null);
  const busy = messages.some((m) => m.status === "pending");

  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, busy]);

  if (!doc) {
    return (
      <main className="thread empty">
        <p>Upload an annual report or pick one on the left to start asking questions.</p>
      </main>
    );
  }

  const submit = (text) => {
    const q = text.trim();
    if (!q || busy) return;
    onAsk(q);
    setDraft("");
  };

  return (
    <main className="thread">
      <header className="thread-head">
        <h2>{doc.filename}</h2>
        <span className="muted">{doc.pages} pages, {doc.chunks} passages indexed</span>
      </header>

      <div className="exchanges" aria-live="polite">
        <Snapshot docId={doc.doc_id} onOpenPage={onOpenPage} />
        {messages.length === 0 && (
          <div className="starters">
            <p className="muted">Try one of these, or ask your own:</p>
            {STARTERS.map((s) => (
              <button key={s} className="starter" onClick={() => submit(s)}>{s}</button>
            ))}
          </div>
        )}
        {messages.map((m) => (
          <Exchange
            key={m.id}
            msg={m}
            activePage={active?.messageId === m.id ? active.page : null}
            onCite={onCite}
          />
        ))}
        <div ref={end} />
      </div>

      <form className="ask" onSubmit={(e) => { e.preventDefault(); submit(draft); }}>
        <label htmlFor="q" className="sr-only">Question about this report</label>
        <textarea
          id="q"
          rows={2}
          maxLength={1000}
          value={draft}
          placeholder="Ask about this report"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(draft); }
          }}
        />
        <button type="submit" disabled={busy || !draft.trim()}>Ask</button>
      </form>
    </main>
  );
}
