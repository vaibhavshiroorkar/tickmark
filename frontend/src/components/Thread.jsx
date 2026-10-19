import { useEffect, useRef, useState } from "react";
import { reportName } from "../format.js";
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
      <h4 className="question">{msg.question}</h4>

      {msg.status === "pending" && <p className="answer pending">Searching the report...</p>}

      {msg.status === "error" && <p className="answer error" role="alert">{msg.error}</p>}

      {msg.status === "done" && msg.insufficient && (
        <div className="answer refused">
          <p>{msg.answer}</p>
          <p className="note">
            FinDoc answers only from this report. If the report should cover this, try the
            report's own wording, such as a statement or note name.
          </p>
        </div>
      )}

      {msg.status === "done" && !msg.insufficient && (
        <div className="answer">
          <p>
            <Figures text={msg.answer} unverified={msg.unverified} />
            {msg.citations.map((p) => (
              <button
                key={p}
                className={activePage === p ? "ref active" : "ref"}
                onClick={() => onCite(msg.id, p)}
                aria-label={`Open PDF page ${p}`}
              >
                p.{p}
              </button>
            ))}
          </p>
          {msg.unverified?.length > 0 && (
            <p className="note warn">
              The underlined figures are not printed on the cited pages. The model may have
              worked them out or taken them from elsewhere. Check before using.
            </p>
          )}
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
        <p>Upload an annual report, or pick one on the left.</p>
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
        <h2>{reportName(doc.filename)}</h2>
        <span className="meta">{doc.pages} pages</span>
      </header>

      <div className="exchanges" aria-live="polite">
        <Snapshot docId={doc.doc_id} onOpenPage={onOpenPage} />

        {messages.length === 0 && (
          <section className="starters" aria-labelledby="starters-title">
            <h3 id="starters-title">Ask the report</h3>
            <ul>
              {STARTERS.map((s) => (
                <li key={s}>
                  <button className="text-button" onClick={() => submit(s)}>{s}</button>
                </li>
              ))}
            </ul>
          </section>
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
          placeholder="Ask a question about this report"
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); submit(draft); }
          }}
        />
        <button type="submit" className="primary" disabled={busy || !draft.trim()}>Ask</button>
      </form>
    </main>
  );
}
