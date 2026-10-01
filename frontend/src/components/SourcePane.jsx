import { pdfUrl } from "../api.js";

// Shows the cited PDF page next to the answer, plus the exact passages the
// model was given, so an analyst can check a figure without leaving the app.
export default function SourcePane({ docId, message, page }) {
  if (!docId || !message || !page) {
    return (
      <section className="source empty" aria-label="Source">
        <p>Click a page number under an answer to open that page here.</p>
      </section>
    );
  }

  const passages = message.sources.filter((s) => s.page === page);

  return (
    <section className="source" aria-label={`Source, PDF page ${page}`}>
      <header className="source-head">
        <h2>PDF page {page}</h2>
        <a href={pdfUrl(docId, page)} target="_blank" rel="noreferrer">Open in new tab</a>
      </header>
      {/* key forces a reload: browsers ignore a change to only the #page part */}
      <iframe key={`${docId}-${page}`} src={pdfUrl(docId, page)} title={`PDF page ${page}`} />
      {passages.length > 0 && (
        <details className="passages" open>
          <summary>Passages from this page the answer used ({passages.length})</summary>
          {passages.map((s, i) => <pre key={i}>{s.text}</pre>)}
        </details>
      )}
    </section>
  );
}
